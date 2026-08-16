from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, School, OlympiadEvent, Inscription, Exam, Result, Announcement


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Información OMMO', {'fields': ('role', 'phone', 'curp', 'shirt_size', 'medical_info', 'grade', 'level', 'curp_file', 'constancia_file')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Información OMMO', {'fields': ('role', 'phone', 'curp', 'shirt_size', 'medical_info', 'grade', 'level')}),
    )
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'curp')


@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ('name', 'cct', 'municipality', 'level', 'is_verified')
    list_filter = ('level', 'is_verified')
    search_fields = ('name', 'cct', 'municipality')


@admin.register(OlympiadEvent)
class OlympiadEventAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'year', 'is_active', 'registration_open')
    list_filter = ('category', 'year', 'is_active', 'registration_open')


@admin.register(Inscription)
class InscriptionAdmin(admin.ModelAdmin):
    list_display = ('folio', 'student', 'event', 'school', 'teacher', 'created_at')
    list_filter = ('event', 'school')
    search_fields = ('folio', 'student__username', 'student__first_name', 'student__last_name')
    readonly_fields = ('folio', 'created_at')


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ('name', 'event', 'date', 'max_score')
    list_filter = ('event', 'date')


@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ('inscription', 'exam', 'score', 'is_qualified', 'medal')
    list_filter = ('is_qualified', 'medal', 'exam__event', 'exam')
    search_fields = ('inscription__folio', 'inscription__student__username', 'inscription__student__first_name')


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ('title', 'event', 'target_role', 'is_important', 'created_at')
    list_filter = ('is_important', 'target_role', 'event')
