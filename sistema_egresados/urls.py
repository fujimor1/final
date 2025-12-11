from django.contrib import admin
from django.urls import path
from django.contrib.auth.views import LogoutView
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(next_page='login'), name='logout'),
    path('', views.home, name='home'),
    
    # Rutas Admin
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('crear-egresado/', views.crear_egresado, name='crear_egresado'),
    path('crear-encuesta/', views.crear_encuesta, name='crear_encuesta'),
    
    # 🚨 NUEVA RUTA PARA ENVIAR ENCUESTA (Ya no usa admin)
    path('enviar-encuesta/<int:encuesta_id>/', views.enviar_encuesta_view, name='enviar_encuesta'),
    
    # Rutas Egresado
    path('mi-perfil/', views.perfil_egresado, name='perfil'),
    path('perfil/editar/', views.egresado_profile_edit, name='perfil_editar'),
    path('encuesta/<uuid:link_id>/', views.responder_encuesta, name='responder_encuesta'),
]