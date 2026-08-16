import random
import string
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class CustomUser(AbstractUser):
    ROLE_ESTUDIANTE = 'estudiante'
    ROLE_MAESTRO = 'maestro'
    ROLE_DELEGADO = 'delegado'
    ROLE_ENTRENADOR = 'entrenador'
    ROLE_ADMINISTRADOR = 'administrador'

    ROLE_CHOICES = [
        (ROLE_ESTUDIANTE, 'Estudiante (Azul)'),
        (ROLE_MAESTRO, 'Maestro (Verde)'),
        (ROLE_DELEGADO, 'Delegado (Rosa/Naranja)'),
        (ROLE_ENTRENADOR, 'Entrenador (Amarillo/Naranja)'),
        (ROLE_ADMINISTRADOR, 'Administrador / Comité (Consola)'),
    ]

    SHIRT_SIZES = [
        ('XS', 'Extra Pequeña (XS)'),
        ('S', 'Pequeña (S)'),
        ('M', 'Mediana (M)'),
        ('L', 'Grande (L)'),
        ('XL', 'Extra Grande (XL)'),
    ]

    LEVEL_CHOICES = [
        ('Primaria', 'Primaria'),
        ('Secundaria', 'Secundaria'),
        ('Bachillerato', 'Bachillerato'),
    ]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_ESTUDIANTE)
    phone = models.CharField(max_length=20, blank=True, verbose_name="Teléfono")
    curp = models.CharField(max_length=18, blank=True, verbose_name="CURP")
    shirt_size = models.CharField(max_length=10, choices=SHIRT_SIZES, blank=True, verbose_name="Talla de Playera")
    medical_info = models.TextField(blank=True, verbose_name="Datos Médicos / Alergias")
    grade = models.CharField(max_length=50, blank=True, verbose_name="Grado Escolar")
    level = models.CharField(max_length=50, choices=LEVEL_CHOICES, blank=True, verbose_name="Nivel Educativo")

    # Document upload fields
    curp_file = models.FileField(upload_to='curp_docs/', blank=True, null=True, verbose_name="Documento CURP")
    constancia_file = models.FileField(upload_to='constancias/', blank=True, null=True, verbose_name="Constancia de Estudios")

    @property
    def role_color_theme(self):
        theme_map = {
            self.ROLE_ESTUDIANTE: 'blue',
            self.ROLE_MAESTRO: 'emerald',
            self.ROLE_DELEGADO: 'pink',
            self.ROLE_ENTRENADOR: 'amber',
            self.ROLE_ADMINISTRADOR: 'slate',
        }
        return theme_map.get(self.role, 'blue')

    def __str__(self):
        full_name = self.get_full_name()
        return f"{full_name if full_name else self.username} ({self.get_role_display()})"


class School(models.Model):
    name = models.CharField(max_length=200, verbose_name="Nombre de la Escuela")
    cct = models.CharField(max_length=20, blank=True, verbose_name="CCT (Clave de Centro de Trabajo)")
    municipality = models.CharField(max_length=100, blank=True, verbose_name="Municipio")
    level = models.CharField(max_length=50, choices=CustomUser.LEVEL_CHOICES, blank=True, verbose_name="Nivel Educativo")
    is_verified = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} - {self.municipality}" if self.municipality else self.name


class OlympiadEvent(models.Model):
    CATEGORY_CHOICES = [
        ('OMM', 'Olimpiada Mexicana de Matemáticas (OMM)'),
        ('OMMFEM', 'Olimpiada Femenil de Matemáticas (OMMFEM)'),
        ('ONMAPSB', 'ONMAPSB'),
        ('OMMEB', 'Olimpiada Mexicana de Matemáticas para Educación Básica (OMMEB)'),
    ]

    name = models.CharField(max_length=200, verbose_name="Nombre del Evento")
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='OMM')
    year = models.IntegerField(default=timezone.now().year)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    registration_open = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.year})"


def generate_unique_folio(year):
    yy = str(year)[-2:]
    while True:
        digits = ''.join(random.choices(string.digits, k=4))
        letters = ''.join(random.choices(string.ascii_uppercase, k=3))
        folio = f"OAX-{yy}-{digits}-{letters}"
        if not Inscription.objects.filter(folio=folio).exists():
            return folio


class Inscription(models.Model):
    student = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='inscriptions', limit_choices_to={'role': CustomUser.ROLE_ESTUDIANTE})
    event = models.ForeignKey(OlympiadEvent, on_delete=models.CASCADE, related_name='inscriptions')
    school = models.ForeignKey(School, on_delete=models.SET_NULL, null=True, blank=True, related_name='inscriptions')
    teacher = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='students_registered', limit_choices_to={'role': CustomUser.ROLE_MAESTRO})
    folio = models.CharField(max_length=20, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('student', 'event')

    def save(self, *args, **kwargs):
        if not self.folio:
            event_year = self.event.year if self.event else timezone.now().year
            self.folio = generate_unique_folio(event_year)
        super().save(*args, **kwargs)

    @property
    def tutor_name(self):
        if self.teacher:
            teacher_name = self.teacher.get_full_name()
            return f"Prof. {teacher_name if teacher_name else self.teacher.username}"
        return "Estudiante Independiente"

    def __str__(self):
        return f"{self.folio} - {self.student.get_full_name()} ({self.event.name})"


class Exam(models.Model):
    event = models.ForeignKey(OlympiadEvent, on_delete=models.CASCADE, related_name='exams')
    name = models.CharField(max_length=150, verbose_name="Nombre del Examen")
    date = models.DateField(default=timezone.now, verbose_name="Fecha del Examen")
    max_score = models.DecimalField(max_digits=5, decimal_places=2, default=100.00)

    def __str__(self):
        return f"{self.name} - {self.event.name}"


class Result(models.Model):
    MEDAL_CHOICES = [
        ('NONE', 'Sin Medalla'),
        ('GOLD', 'Medalla de Oro'),
        ('SILVER', 'Medalla de Plata'),
        ('BRONZE', 'Medalla de Bronce'),
        ('HONORABLE_MENTION', 'Mención Honorífica'),
    ]

    inscription = models.ForeignKey(Inscription, on_delete=models.CASCADE, related_name='results')
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='results')
    score = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    is_qualified = models.BooleanField(default=False, verbose_name="Clasificado a Siguiente Etapa")
    medal = models.CharField(max_length=20, choices=MEDAL_CHOICES, default='NONE')
    remarks = models.CharField(max_length=255, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('inscription', 'exam')

    def __str__(self):
        return f"{self.inscription.student.get_full_name()} - {self.exam.name}: {self.score}"


class Announcement(models.Model):
    title = models.CharField(max_length=200, verbose_name="Título")
    content = models.TextField(verbose_name="Contenido")
    event = models.ForeignKey(OlympiadEvent, on_delete=models.CASCADE, null=True, blank=True, related_name='announcements')
    target_role = models.CharField(max_length=20, choices=CustomUser.ROLE_CHOICES, blank=True, null=True, verbose_name="Rol Destino (Vacío para todos)")
    created_at = models.DateTimeField(auto_now_add=True)
    is_important = models.BooleanField(default=False)

    def __str__(self):
        return self.title
