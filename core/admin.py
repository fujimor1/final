from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import Egresado, Encuesta, Pregunta, Respuesta, Opcion, EnvioEncuesta, Notificacion

# ====================================================================
# 1. Configuración de Egresado y Usuario (Inline)
# ====================================================================

class EgresadoInline(admin.StackedInline):
    """Muestra el perfil Egresado debajo del Usuario en el Admin (Edición)."""
    model = Egresado
    can_delete = False
    verbose_name_plural = 'Información del Egresado'
    
    fieldsets = (
        (None, {'fields': ('dni', 'telefono')}),
        ('Enlaces (CV y LinkedIn)', {'fields': ('linkedin_link', 'cv_pdf_link')}),
        ('Historial Laboral', {'fields': ('empresa_actual', 'cargo', 'salario')}),
    )

    # Solo se permite agregar/editar el Inline si el User ya existe (obj is not None).
    # Esto evita el error UNIQUE constraint failed al crear un nuevo usuario.
    def has_add_permission(self, request, obj=None):
        return obj is not None

class CustomUserAdmin(BaseUserAdmin):
    """Reemplaza la vista por defecto de User."""
    inlines = (EgresadoInline,)
    
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff')
    
    # Campo para la creación de un nuevo usuario (sin el Inline, para evitar errores)
    add_form_template = 'admin/auth/user/add_form.html' 
    
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        
        # Lógica para crear el perfil Egresado automáticamente al crear un nuevo usuario
        if not change and not hasattr(obj, 'perfil'):
             # Creamos la instancia del perfil Egresado si no existe
             Egresado.objects.create(user=obj, dni=obj.username)


# ====================================================================
# 2. Configuración de Egresado (Vista Separada para Gestión)
# ====================================================================

@admin.register(Egresado)
class EgresadoAdmin(admin.ModelAdmin):
    """Vista principal para gestionar (listar, filtrar, buscar) todos los perfiles de egresados."""
    list_display = ('get_full_name', 'dni', 'telefono', 'empresa_actual', 'cargo')
    search_fields = ('user__first_name', 'user__last_name', 'dni', 'empresa_actual')
    list_filter = ('empresa_actual', 'cargo')
    
    fieldsets = (
        ('Información de Usuario', {'fields': ('user', 'dni', 'telefono')}),
        ('Enlaces y Documentos', {'fields': ('linkedin_link', 'cv_pdf_link')}),
        ('Historial Laboral', {'fields': ('empresa_actual', 'cargo', 'salario')}),
    )
    
    # El campo 'user' debe ser de solo lectura para evitar errores de OneToOneField
    readonly_fields = ('user',)

    @admin.display(description='Nombre Completo')
    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username


# ====================================================================
# 3. Constructor de Encuestas Dinámicas (Google Forms Style)
# ====================================================================

class OpcionInline(admin.TabularInline):
    """Inline para añadir opciones a las preguntas de opción múltiple"""
    model = Opcion
    extra = 3 

class PreguntaInline(admin.StackedInline): 
    """Permite añadir preguntas de diferentes tipos (Text, Choice) a la encuesta."""
    model = Pregunta
    extra = 1
    # Añadimos el nuevo Inline de Opciones dentro de Pregunta
    inlines = [OpcionInline] 
    fieldsets = (
        (None, {
            'fields': (('orden', 'tipo_pregunta'), 'texto_pregunta')
        }),
    )

@admin.register(Encuesta)
class EncuestaAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'fecha_creacion', 'activa', 'link_id_short')
    readonly_fields = ('link_id',)
    inlines = [PreguntaInline] 
    
    def link_id_short(self, obj):
        return str(obj.link_id)[:8] + '...'
    link_id_short.short_description = 'Link ID'

# ====================================================================
# 4. Envíos Dirigidos y Notificaciones (HU03)
# ====================================================================

@admin.register(EnvioEncuesta)
class EnvioEncuestaAdmin(admin.ModelAdmin):
    list_display = ('encuesta', 'egresado_nombre', 'enviado', 'fecha_envio')
    list_filter = ('encuesta', 'enviado')
    # Permite buscar egresados por ID (más eficiente)
    raw_id_fields = ('egresado',) 
    
    def egresado_nombre(self, obj):
        return f"{obj.egresado.user.first_name} {obj.egresado.user.last_name}"
    egresado_nombre.short_description = 'Egresado'
    
    # 📝 ACCIÓN: Crea la Notificación y el link de acceso.
    actions = ['notificar_egresados']

    @admin.action(description='Notificar a los egresados seleccionados (crear Notificacion)')
    def notificar_egresados(self, request, queryset):
        for envio in queryset:
            if not envio.enviado:
                # 1. Crea la notificación (HU03) con el link único
                Notificacion.objects.create(
                    egresado=envio.egresado,
                    titulo=f"¡Nueva Encuesta Pendiente! {envio.encuesta.titulo}",
                    mensaje=f"Tienes una encuesta pendiente. Haz clic en el link para responder: /encuesta/{envio.encuesta.link_id}/"
                )
                # 2. Marca como enviado
                envio.enviado = True
                envio.save()
        self.message_user(request, f"{queryset.count()} notificaciones de encuesta creadas.")

# 5. Registro Final
try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass 
admin.site.register(User, CustomUserAdmin)
# Registrar el modelo Notificacion para que el administrador pueda verlas/gestionarlas.
@admin.register(Notificacion)
class NotificacionAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'egresado', 'fecha_envio', 'leido')
    list_filter = ('leido',)