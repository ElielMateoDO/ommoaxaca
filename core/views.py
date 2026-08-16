import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponseForbidden, JsonResponse
from .models import CustomUser, School, OlympiadEvent, Inscription, Exam, Result, Announcement
from .services import apply_cutoff_with_ties

# --- PUBLIC VIEWS ---

def index_view(request):
    announcements = Announcement.objects.filter(is_important=True).order_by('-created_at')[:5]
    events = OlympiadEvent.objects.filter(is_active=True)
    return render(request, 'public/index.html', {
        'announcements': announcements,
        'events': events,
    })

def omm_view(request):
    event = OlympiadEvent.objects.filter(category='OMM', is_active=True).first()
    return render(request, 'public/omm.html', {'event': event})

def ommfem_view(request):
    event = OlympiadEvent.objects.filter(category='OMMFEM', is_active=True).first()
    return render(request, 'public/ommfem.html', {'event': event})

def onmapsb_view(request):
    event = OlympiadEvent.objects.filter(category='ONMAPSB', is_active=True).first()
    return render(request, 'public/onmapsb.html', {'event': event})

def ommeb_view(request):
    event = OlympiadEvent.objects.filter(category='OMMEB', is_active=True).first()
    return render(request, 'public/ommeb.html', {'event': event})

def contacto_view(request):
    return render(request, 'public/contacto.html')

def terminos_view(request):
    return render(request, 'public/terminos.html')

def privacidad_view(request):
    return render(request, 'public/privacidad.html')

def reglamento_view(request):
    return render(request, 'public/reglamento.html')

def entrenate_view(request):
    return render(request, 'public/entrenate.html')


# --- AUTHENTICATION VIEWS ---

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')

    schools = School.objects.all().order_by('name')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        role = request.POST.get('role', CustomUser.ROLE_ESTUDIANTE)
        phone = request.POST.get('phone', '').strip()
        curp = request.POST.get('curp', '').strip().upper()
        grade = request.POST.get('grade', '')
        level = request.POST.get('level', '')
        shirt_size = request.POST.get('shirt_size', '')
        medical_info = request.POST.get('medical_info', '')

        # RESTRICTION: Only Student and Teacher roles can be registered publicly
        if role not in [CustomUser.ROLE_ESTUDIANTE, CustomUser.ROLE_MAESTRO]:
            messages.error(request, "Error: Solamente se pueden registrar cuentas de Estudiante o Maestro.")
            return render(request, 'registration/register.html', {'schools': schools})

        if password != password_confirm:
            messages.error(request, "Las contraseñas no coinciden.")
            return render(request, 'registration/register.html', {'schools': schools})

        if CustomUser.objects.filter(username=username).exists():
            messages.error(request, "El nombre de usuario ya está en uso.")
            return render(request, 'registration/register.html', {'schools': schools})

        if CustomUser.objects.filter(email=email).exists():
            messages.error(request, "El correo electrónico ya está registrado.")
            return render(request, 'registration/register.html', {'schools': schools})

        user = CustomUser.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            role=role,
            phone=phone,
            curp=curp,
            grade=grade,
            level=level,
            shirt_size=shirt_size,
            medical_info=medical_info,
        )

        # Handle CURP & Constancia file upload if provided
        if 'curp_file' in request.FILES:
            user.curp_file = request.FILES['curp_file']
        if 'constancia_file' in request.FILES:
            user.constancia_file = request.FILES['constancia_file']
        user.save()

        # Check if student wants to auto-inscribe in active default event
        school_id = request.POST.get('school_id')
        event_id = request.POST.get('event_id')
        if role == CustomUser.ROLE_ESTUDIANTE and event_id:
            try:
                event = OlympiadEvent.objects.get(pk=event_id, is_active=True)
                school = School.objects.filter(pk=school_id).first() if school_id else None
                Inscription.objects.create(
                    student=user,
                    event=event,
                    school=school,
                    teacher=None  # Student registered independently
                )
            except Exception as e:
                pass

        login(request, user)
        messages.success(request, f"¡Bienvenido(a), {user.first_name}! Tu cuenta ha sido creada exitosamente.")
        return redirect('dashboard')

    events = OlympiadEvent.objects.filter(is_active=True, registration_open=True)
    return render(request, 'registration/register.html', {'schools': schools, 'events': events})


# --- DASHBOARD ROUTER & ROLE VIEWS ---

@login_required
def dashboard_view(request):
    user = request.user

    if user.role == CustomUser.ROLE_ESTUDIANTE:
        return student_dashboard(request)
    elif user.role == CustomUser.ROLE_MAESTRO:
        return teacher_dashboard(request)
    elif user.role == CustomUser.ROLE_DELEGADO:
        return delegate_dashboard(request)
    elif user.role == CustomUser.ROLE_ENTRENADOR:
        return coach_dashboard(request)
    elif user.role == CustomUser.ROLE_ADMINISTRADOR or user.is_staff or user.is_superuser:
        return admin_dashboard(request)
    else:
        return student_dashboard(request)


@login_required
def student_dashboard(request):
    user = request.user
    inscriptions = Inscription.objects.filter(student=user).select_related('event', 'school', 'teacher')

    # Get all results for student
    results = Result.objects.filter(inscription__student=user).select_related('exam', 'inscription__event')
    medals = [r for r in results if r.medal != 'NONE']
    qualified_results = [r for r in results if r.is_qualified]

    announcements = Announcement.objects.filter(
        Q(target_role__isnull=True) | Q(target_role='') | Q(target_role=CustomUser.ROLE_ESTUDIANTE)
    ).order_by('-created_at')[:5]

    active_events = OlympiadEvent.objects.filter(is_active=True, registration_open=True).exclude(
        inscriptions__student=user
    )

    return render(request, 'dashboard/student_dashboard.html', {
        'student': user,
        'inscriptions': inscriptions,
        'results': results,
        'medals': medals,
        'qualified_results': qualified_results,
        'announcements': announcements,
        'active_events': active_events,
    })


@login_required
def teacher_dashboard(request):
    if request.user.role != CustomUser.ROLE_MAESTRO and not request.user.is_superuser:
        return HttpResponseForbidden("Acceso reservado para Maestros.")

    teacher = request.user
    registered_students = CustomUser.objects.filter(
        inscriptions__teacher=teacher
    ).distinct().order_by('first_name', 'last_name')

    inscriptions = Inscription.objects.filter(teacher=teacher).select_related('student', 'event', 'school')
    schools = School.objects.all().order_by('name')
    active_events = OlympiadEvent.objects.filter(is_active=True, registration_open=True)

    return render(request, 'dashboard/teacher_dashboard.html', {
        'teacher': teacher,
        'registered_students': registered_students,
        'inscriptions': inscriptions,
        'schools': schools,
        'active_events': active_events,
    })


@login_required
def delegate_dashboard(request):
    if request.user.role != CustomUser.ROLE_DELEGADO and not request.user.is_superuser:
        return HttpResponseForbidden("Acceso reservado para Delegados.")

    total_inscriptions = Inscription.objects.count()
    schools_count = School.objects.count()
    events = OlympiadEvent.objects.all()

    return render(request, 'dashboard/delegate_dashboard.html', {
        'total_inscriptions': total_inscriptions,
        'schools_count': schools_count,
        'events': events,
    })


@login_required
def coach_dashboard(request):
    if request.user.role != CustomUser.ROLE_ENTRENADOR and not request.user.is_superuser:
        return HttpResponseForbidden("Acceso reservado para Entrenadores.")

    exams = Exam.objects.all().select_related('event')
    return render(request, 'dashboard/coach_dashboard.html', {
        'exams': exams,
    })


@login_required
def admin_dashboard(request):
    if request.user.role != CustomUser.ROLE_ADMINISTRADOR and not request.user.is_staff and not request.user.is_superuser:
        return HttpResponseForbidden("Acceso reservado para Administradores.")

    users_count = CustomUser.objects.count()
    students_count = CustomUser.objects.filter(role=CustomUser.ROLE_ESTUDIANTE).count()
    teachers_count = CustomUser.objects.filter(role=CustomUser.ROLE_MAESTRO).count()
    inscriptions_count = Inscription.objects.count()
    exams = Exam.objects.all().select_related('event')

    return render(request, 'dashboard/admin_dashboard.html', {
        'users_count': users_count,
        'students_count': students_count,
        'teachers_count': teachers_count,
        'inscriptions_count': inscriptions_count,
        'exams': exams,
    })


# --- ACTION VIEWS ---

@login_required
def student_inscribe_view(request):
    if request.method == 'POST':
        event_id = request.POST.get('event_id')
        school_id = request.POST.get('school_id')

        event = get_object_or_404(OlympiadEvent, pk=event_id, is_active=True)
        school = School.objects.filter(pk=school_id).first() if school_id else None

        inscription, created = Inscription.objects.get_or_create(
            student=request.user,
            event=event,
            defaults={'school': school, 'teacher': None}
        )

        if created:
            messages.success(request, f"Inscripción exitosa. Tu folio generado es {inscription.folio}")
        else:
            messages.info(request, f"Ya estabas inscrito a este evento con el folio {inscription.folio}")

    return redirect('dashboard')


@login_required
def teacher_register_student(request):
    if request.user.role != CustomUser.ROLE_MAESTRO and not request.user.is_superuser:
        return HttpResponseForbidden("Acceso denegado.")

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip()
        curp = request.POST.get('curp', '').strip().upper()
        grade = request.POST.get('grade', '')
        level = request.POST.get('level', '')
        shirt_size = request.POST.get('shirt_size', '')
        event_id = request.POST.get('event_id')
        school_id = request.POST.get('school_id')

        # Auto generate username if not provided
        username = f"estudiante_{curp[:8].lower()}" if curp else f"est_{first_name.lower()}_{last_name.lower()}"
        base_username = username
        counter = 1
        while CustomUser.objects.filter(username=username).exists():
            username = f"{base_username}_{counter}"
            counter += 1

        student = CustomUser.objects.create_user(
            username=username,
            email=email if email else f"{username}@ommoaxaca.temp",
            password="OMMOaxacaStudent2026!",
            first_name=first_name,
            last_name=last_name,
            role=CustomUser.ROLE_ESTUDIANTE,
            curp=curp,
            grade=grade,
            level=level,
            shirt_size=shirt_size,
        )

        if 'curp_file' in request.FILES:
            student.curp_file = request.FILES['curp_file']
        if 'constancia_file' in request.FILES:
            student.constancia_file = request.FILES['constancia_file']
        student.save()

        if event_id:
            event = OlympiadEvent.objects.get(pk=event_id)
            school = School.objects.filter(pk=school_id).first() if school_id else None
            inscription = Inscription.objects.create(
                student=student,
                event=event,
                school=school,
                teacher=request.user
            )
            messages.success(request, f"Alumno registrado e inscrito exitosamente con folio: {inscription.folio}")
        else:
            messages.success(request, f"Alumno {student.get_full_name()} registrado exitosamente.")

    return redirect('dashboard')


@login_required
def admin_run_cutoff(request):
    if request.user.role != CustomUser.ROLE_ADMINISTRADOR and not request.user.is_staff and not request.user.is_superuser:
        return HttpResponseForbidden("Acceso denegado.")

    if request.method == 'POST':
        exam_id = request.POST.get('exam_id')
        cutoff_count = int(request.POST.get('cutoff_count', 10))

        res = apply_cutoff_with_ties(exam_id, cutoff_count)
        if res['success']:
            messages.success(request, res['message'])
        else:
            messages.error(request, res.get('error', 'Error al ejecutar corte.'))

    return redirect('dashboard')
