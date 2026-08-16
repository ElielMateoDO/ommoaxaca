from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # Public pages
    path('', views.index_view, name='index'),
    path('omm/', views.omm_view, name='omm'),
    path('ommfem/', views.ommfem_view, name='ommfem'),
    path('onmapsb/', views.onmapsb_view, name='onmapsb'),
    path('ommeb/', views.ommeb_view, name='ommeb'),
    path('contacto/', views.contacto_view, name='contacto'),
    path('terminos/', views.terminos_view, name='terminos'),
    path('privacidad/', views.privacidad_view, name='privacidad'),
    path('reglamento/', views.reglamento_view, name='reglamento'),
    path('entrenate/', views.entrenate_view, name='entrenate'),

    # Auth URLs
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('register/', views.register_view, name='register'),

    # Password Reset via transactional SMTP email
    path('password_reset/', auth_views.PasswordResetView.as_view(template_name='registration/password_reset.html'), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(template_name='registration/password_reset_done.html'), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='registration/password_reset_confirm.html'), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(template_name='registration/password_reset_complete.html'), name='password_reset_complete'),

    # Dashboards & Actions
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('student/inscribe/', views.student_inscribe_view, name='student_inscribe'),
    path('teacher/register-student/', views.teacher_register_student, name='teacher_register_student'),
    path('admin-console/run-cutoff/', views.admin_run_cutoff, name='admin_run_cutoff'),
]
