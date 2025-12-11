from django.contrib import admin
from django.urls import path
from django.contrib.auth.views import LogoutView
from core import views

urlpatterns = [
    # Rutas de Administración de Django
    path('admin/', admin.site.urls),
    
    # --- Rutas de Autenticación y Home ---
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(next_page='login'), name='logout'), # Agregada redirección a 'login'
    path('', views.home, name='home'),
    
    # --- Rutas del ADMIN ---
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('crear-egresado/', views.crear_egresado, name='crear_egresado'),
    path('crear-encuesta/', views.crear_encuesta, name='crear_encuesta'),
    
    # --- Rutas del EGRESADO ---
    # Nombre 'perfil' usado para la vista de LECTURA (perfil_egresado)
    path('mi-perfil/', views.perfil_egresado, name='perfil'), 
    
    # 🔑 CORRECCIÓN DE NOMBRE: Usar 'perfil_editar' para la URL de edición
    # La vista de edición (egresado_profile_edit) ahora redireccionará a 'perfil'.
    path('perfil/editar/', views.egresado_profile_edit, name='perfil_editar'), 
    
    # Ruta de encuesta (usando el tipo UUID para el link_id)
    path('encuesta/<uuid:link_id>/', views.responder_encuesta, name='responder_encuesta'),
]