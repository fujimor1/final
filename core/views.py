from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib import messages
from .models import Egresado, Encuesta, Pregunta, Respuesta
# 🔑 CORRECCIÓN: Importar todos los formularios necesarios
from .forms import AdminUserCreationForm, CrearEncuestaForm, EgresadoProfileForm

# --- Vistas de Autenticación ---
class CustomLoginView(LoginView):
    template_name = 'login.html'
    redirect_authenticated_user = True

def is_admin(user):
    return user.is_staff

def is_egresado(user):
    return not user.is_staff

# --- Vistas del ADMIN ---

@user_passes_test(is_admin)
def admin_dashboard(request):
    """Panel principal del Administrador"""
    egresados = Egresado.objects.all()
    encuestas = Encuesta.objects.all()
    
    # Notificación simple: contar respuestas recientes
    respuestas_count = Respuesta.objects.count()
    
    return render(request, 'admin_dashboard.html', {
        'egresados': egresados,
        'encuestas': encuestas,
        'respuestas_count': respuestas_count
    })

@user_passes_test(is_admin)
def crear_egresado(request):
    if request.method == 'POST':
        # 🔑 NOTA: Usar AdminUserCreationForm si renombraste el formulario de forms.py
        form = CrearEgresadoForm(request.POST) 
        if form.is_valid():
            form.save()
            messages.success(request, "Egresado creado correctamente.")
            return redirect('admin_dashboard')
    else:
        form = CrearEgresadoForm()
    return render(request, 'admin_form.html', {'form': form, 'titulo': 'Nuevo Egresado'})

@user_passes_test(is_admin)
def crear_encuesta(request):
    if request.method == 'POST':
        form = CrearEncuestaForm(request.POST)
        if form.is_valid():
            encuesta = form.save()
            # Creamos 3 preguntas por defecto 
            Pregunta.objects.create(encuesta=encuesta, texto_pregunta="¿Estás trabajando actualmente?")
            Pregunta.objects.create(encuesta=encuesta, texto_pregunta="¿El salario corresponde a tus expectativas?")
            Pregunta.objects.create(encuesta=encuesta, texto_pregunta="¿Recomendarías la universidad?")
            messages.success(request, "Encuesta creada y preguntas generadas.")
            return redirect('admin_dashboard')
    else:
        form = CrearEncuestaForm()
    return render(request, 'admin_form.html', {'form': form, 'titulo': 'Nueva Encuesta'})

# --- Vistas del EGRESADO ---

@login_required
def perfil_egresado(request):
    """Vista de solo lectura para el egresado. Asumimos URL name='perfil'"""
    try:
        perfil = request.user.perfil
    except Egresado.DoesNotExist:
        messages.error(request, "No tienes perfil de egresado asignado.")
        return redirect('home')
        
    return render(request, 'perfil_readonly.html', {'egresado': perfil})

@login_required
def responder_encuesta(request, link_id):
    """Acceso mediante LINK"""
    encuesta = get_object_or_404(Encuesta, link_id=link_id, activa=True)
    
    # Verificar si ya respondió
    if Respuesta.objects.filter(encuesta=encuesta, egresado=request.user.perfil).exists():
        messages.info(request, "Ya has respondido esta encuesta.")
        return redirect('perfil')

    if request.method == 'POST':
        # Guardar respuestas
        for pregunta in encuesta.preguntas.all():
            respuesta_texto = request.POST.get(f'pregunta_{pregunta.id}')
            Respuesta.objects.create(
                encuesta=encuesta,
                pregunta=pregunta,
                egresado=request.user.perfil,
                texto_respuesta=respuesta_texto
            )
        messages.success(request, "¡Gracias por responder la encuesta!")
        return redirect('perfil')
        
    return render(request, 'responder_encuesta.html', {'encuesta': encuesta})

def home(request):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('admin_dashboard')
        else:
            # Asumimos que la URL de perfil se llama 'perfil'
            return redirect('perfil') 
    return redirect('login')

@login_required
def egresado_profile_edit(request):
    """Permite al usuario logeado editar su propio perfil de Egresado."""
    # 1. Intentamos obtener el perfil del usuario actual
    try:
        egresado = request.user.perfil 
    except Egresado.DoesNotExist:
        messages.error(request, "Tu perfil de egresado aún no está registrado. Contacta al administrador.")
        return redirect('home')
    
    if request.method == 'POST':
        # 2. Inicializamos el formulario con los datos POST y la instancia actual
        form = EgresadoProfileForm(request.POST, instance=egresado)
        if form.is_valid():
            form.save()
            messages.success(request, '🎉 ¡Tu perfil ha sido actualizado exitosamente!')
            # 🔑 CORRECCIÓN: Redirigir a 'perfil' (la vista de lectura) en lugar de 'egresado_profile'
            return redirect('perfil') 
        else:
            messages.error(request, '❌ Error al actualizar el perfil. Por favor, revisa los datos ingresados.')
    else:
        # 4. GET: Inicializamos el formulario con los datos existentes
        form = EgresadoProfileForm(instance=egresado)

    context = {
        'form': form,
        'egresado': egresado,
        'user': request.user
    }
    # 🔑 CORRECCIÓN: El template debe ser solo el nombre del archivo, no la ruta completa
    return render(request, 'egresado_profile_form.html', context)