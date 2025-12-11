from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib import messages
from .models import Egresado, Encuesta, Pregunta, Respuesta, Notificacion, EnvioEncuesta
# Importamos los formularios correctos definidos en forms.py
from .forms import AdminUserCreationForm, EgresadoProfileForm 

# ====================================================================
# VISTAS DE AUTENTICACIÓN Y ROLES
# ====================================================================

class CustomLoginView(LoginView):
    template_name = 'login.html'
    redirect_authenticated_user = True 

def is_admin(user):
    # Un usuario es administrador si es staff
    return user.is_staff

def is_egresado(user):
    # Un usuario es egresado si está autenticado y NO es staff
    return user.is_authenticated and not user.is_staff

def home(request):
    """Redirecciona según el estado de autenticación y el rol."""
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('admin_dashboard')
        else:
            return redirect('perfil')
    return redirect('login')


# ====================================================================
# VISTAS DEL ADMINISTRADOR
# ====================================================================

@user_passes_test(is_admin)
def admin_dashboard(request):
    """Panel principal del Administrador"""
    egresados = Egresado.objects.all()
    encuestas = Encuesta.objects.all()
    respuestas_count = Respuesta.objects.count()
    
    return render(request, 'admin_dashboard.html', {
        'egresados': egresados,
        'encuestas': encuestas,
        'respuestas_count': respuestas_count
    })

@user_passes_test(is_admin)
def crear_egresado(request):
    """Administrador crea egresado (DNI=Contraseña) usando formulario web."""
    if request.method == 'POST':
        form = AdminUserCreationForm(request.POST)
        if form.is_valid():
            form.save() # Crea User y Egresado
            messages.success(request, "Egresado creado correctamente.")
            return redirect('admin_dashboard')
    else:
        form = AdminUserCreationForm()
    return render(request, 'admin_form.html', {'form': form, 'titulo': 'Nuevo Egresado'})

@user_passes_test(is_admin)
def crear_encuesta(request):
    """
    Vista personalizada para crear Encuestas y Preguntas dinámicamente
    estilo Google Forms (Sin Django Admin).
    """
    if request.method == 'POST':
        # 1. Guardar datos básicos de la Encuesta
        titulo = request.POST.get('titulo')
        descripcion = request.POST.get('descripcion')
        
        nueva_encuesta = Encuesta.objects.create(
            titulo=titulo,
            descripcion=descripcion
        )
        
        # 2. Procesar las preguntas dinámicas del HTML
        preguntas_texto = request.POST.getlist('preguntas[]')
        tipos_pregunta = request.POST.getlist('tipos[]')
        
        for index, texto in enumerate(preguntas_texto):
            if texto.strip(): # Solo si tiene texto
                tipo = tipos_pregunta[index] if index < len(tipos_pregunta) else 'text'
                
                Pregunta.objects.create(
                    encuesta=nueva_encuesta,
                    texto_pregunta=texto,
                    tipo_pregunta=tipo,
                    orden=index + 1
                )
        
        messages.success(request, f"Encuesta '{titulo}' creada con {len(preguntas_texto)} preguntas.")
        return redirect('admin_dashboard')

    return render(request, 'crear_encuesta.html')

@user_passes_test(is_admin)
def enviar_encuesta_view(request, encuesta_id):
    """
    Vista personalizada para seleccionar egresados y enviar la encuesta.
    Reemplaza la acción del Django Admin.
    """
    encuesta = get_object_or_404(Encuesta, id=encuesta_id)
    egresados = Egresado.objects.all()

    if request.method == 'POST':
        seleccionados_ids = request.POST.getlist('egresados_ids')
        
        if not seleccionados_ids:
            messages.error(request, "Debes seleccionar al menos un egresado.")
        else:
            count = 0
            for egresado_id in seleccionados_ids:
                egresado = Egresado.objects.get(id=egresado_id)
                
                # Crear registro de envío si no existe
                envio, created = EnvioEncuesta.objects.get_or_create(
                    encuesta=encuesta,
                    egresado=egresado
                )
                
                # Si no ha sido enviado antes, creamos la notificación
                if not envio.enviado:
                    Notificacion.objects.create(
                        egresado=egresado,
                        titulo=f"¡Nueva Encuesta! {encuesta.titulo}",
                        mensaje=f"Tienes una encuesta pendiente. Haz clic para responder: /encuesta/{encuesta.link_id}/"
                    )
                    envio.enviado = True
                    envio.save()
                    count += 1
            
            if count > 0:
                messages.success(request, f"Encuesta enviada a {count} egresados.")
            else:
                messages.warning(request, "La encuesta ya había sido enviada a los usuarios seleccionados.")
                
            return redirect('admin_dashboard')

    return render(request, 'enviar_encuesta.html', {'encuesta': encuesta, 'egresados': egresados})


# ====================================================================
# VISTAS DEL EGRESADO
# ====================================================================

@login_required
@user_passes_test(is_egresado)
def perfil_egresado(request):
    """Vista de solo lectura (HU02 Admin) y de Notificaciones (HU03)"""
    try:
        perfil = request.user.perfil
    except Egresado.DoesNotExist:
        messages.error(request, "No tienes perfil de egresado asignado.")
        return redirect('home')
    
    # Obtener Notificaciones (HU03)
    notificaciones = perfil.notificaciones.all().order_by('-fecha_envio')
        
    return render(request, 'perfil_readonly.html', {
        'egresado': perfil,
        'notificaciones': notificaciones 
    })

@login_required
@user_passes_test(is_egresado)
def egresado_profile_edit(request):
    """Vista para que el egresado edite su información básica (contacto/enlaces)."""
    perfil = get_object_or_404(Egresado, user=request.user)
    
    if request.method == 'POST':
        form = EgresadoProfileForm(request.POST, instance=perfil)
        if form.is_valid():
            form.save()
            messages.success(request, 'Perfil actualizado correctamente.')
            return redirect('perfil')
    else:
        form = EgresadoProfileForm(instance=perfil)

    return render(request, 'egresado_profile_edit.html', {
        'form': form, 
        'egresado': perfil, 
        'titulo': 'Editar Perfil y Contacto'
    })


@login_required
def responder_encuesta(request, link_id):
    """Maneja el acceso por link y el guardado de respuestas dinámicas."""
    try:
        egresado = request.user.perfil
    except Egresado.DoesNotExist:
        messages.error(request, "Tu cuenta no tiene un perfil de egresado.")
        return redirect('home')
        
    encuesta = get_object_or_404(Encuesta, link_id=link_id, activa=True)
    
    # VERIFICACIÓN DE SEGURIDAD: Solo destinatarios pueden responder
    if not EnvioEncuesta.objects.filter(egresado=egresado, encuesta=encuesta).exists():
         messages.error(request, "No estás autorizado a responder esta encuesta. No fuiste seleccionado como destinatario.")
         return redirect('perfil')

    # Verificar si ya respondió
    if Respuesta.objects.filter(encuesta=encuesta, egresado=egresado).exists():
        messages.info(request, "Ya has respondido esta encuesta.")
        return redirect('perfil')

    if request.method == 'POST':
        # Guardar respuestas DINÁMICAS
        for pregunta in encuesta.preguntas.all():
            respuesta_texto = request.POST.get(f'pregunta_{pregunta.id}')
            
            if respuesta_texto:
                 Respuesta.objects.create(
                    encuesta=encuesta,
                    pregunta=pregunta,
                    egresado=egresado,
                    texto_respuesta=respuesta_texto
                )

        messages.success(request, f"¡Gracias! Respuestas de la encuesta '{encuesta.titulo}' enviadas.")
        return redirect('perfil')
        
    return render(request, 'responder_encuesta.html', {'encuesta': encuesta})