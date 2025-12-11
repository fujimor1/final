from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import Egresado, Encuesta, Pregunta, Respuesta

# ====================================================================
# 1. Configuración de Egresado y Usuario (Inline)
# ====================================================================

class EgresadoInline(admin.StackedInline):
    """
    Muestra el perfil Egresado justo debajo del Usuario en el Admin.
    Esto es útil para crear el perfil inmediatamente después de crear el usuario.
    """
    model = Egresado
    can_delete = False
    verbose_name_plural = 'Información del Egresado'
    
    # Aquí incluimos TODOS los campos que el administrador debe poder editar
    fieldsets = (
        (None, {
            'fields': ('dni', 'telefono'),
            'description': 'Datos personales.'
        }),
        ('Enlaces (CV y LinkedIn)', {
            'fields': ('linkedin_link', 'cv_pdf_link'),
        }),
        ('Historial Laboral', {
            'fields': ('empresa_actual', 'cargo', 'salario'),
        }),
    )

    # 🔑 Mejorar: Permitir añadir el inline solo si el objeto User ya existe
    def has_add_permission(self, request, obj=None):
        return obj is not None

class CustomUserAdmin(BaseUserAdmin):
    """
    Controla cómo se muestra el Usuario de Django para el Admin.
    Reemplaza la vista por defecto de User.
    """
    inlines = (EgresadoInline,)
    
    # Aseguramos que el DNI sea el nombre de usuario y se pueda editar
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff')
    
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        
        # Lógica para crear el perfil Egresado automáticamente al crear un nuevo usuario
        if not change:
            # Creamos la instancia del perfil Egresado si no existe
            # Usamos el username (DNI) como valor por defecto para el campo dni del Egresado
            Egresado.objects.create(user=obj, dni=obj.username)


# ====================================================================
# 2. Configuración de Egresado (Vista Separada para Gestión)
# ====================================================================

@admin.register(Egresado)
class EgresadoAdmin(admin.ModelAdmin):
    """
    Vista principal para gestionar (listar, filtrar, buscar) todos los perfiles de egresados.
    """
    # Campos que se muestran en la lista de egresados (list_display)
    list_display = ('get_full_name', 'dni', 'telefono', 'empresa_actual', 'cargo')
    # Campos por los que se puede buscar
    search_fields = ('user__first_name', 'user__last_name', 'dni', 'empresa_actual')
    # Campos por los que se puede filtrar
    list_filter = ('empresa_actual', 'cargo')
    
    # Agrupación de campos en el formulario de edición (debe ser el mismo que el Inline)
    fieldsets = (
        ('Información de Usuario', {
            'fields': ('user', 'dni', 'telefono'),
            'description': 'Datos básicos del egresado.'
        }),
        ('Enlaces y Documentos', {
            'fields': ('linkedin_link', 'cv_pdf_link'),
            'classes': ('collapse',), # Oculta la sección por defecto para mayor claridad
        }),
        ('Historial Laboral', {
            'fields': ('empresa_actual', 'cargo', 'salario'),
            'description': 'Datos laborales que serán llenados por el administrador.'
        }),
    )
    
    # El campo 'user' debe ser de solo lectura para evitar problemas de OneToOneField
    # cuando se edita un egresado existente.
    readonly_fields = ('user',)

    # Función auxiliar para mostrar el nombre completo en list_display
    @admin.display(description='Nombre Completo')
    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username


# ====================================================================
# 3. Configuración para Encuestas y Respuestas
# ====================================================================

class PreguntaInline(admin.TabularInline):
    """Permite añadir preguntas directamente al crear la encuesta"""
    model = Pregunta
    extra = 3  # Muestra 3 campos de pregunta vacíos por defecto

@admin.register(Encuesta)
class EncuestaAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'fecha_creacion', 'activa', 'link_id_short')
    readonly_fields = ('link_id',)
    inlines = [PreguntaInline]
    
    def link_id_short(self, obj):
        return str(obj.link_id)[:8] + '...'
    link_id_short.short_description = 'Link ID'


# 4. Registro de Respuestas (Solo vista)
@admin.register(Respuesta)
class RespuestaAdmin(admin.ModelAdmin):
    list_display = ('egresado_nombre', 'encuesta_titulo', 'pregunta', 'fecha_respuesta')
    list_filter = ('encuesta', 'fecha_respuesta')
    search_fields = ('egresado__user__username', 'texto_respuesta')
    
    def egresado_nombre(self, obj):
        return f"{obj.egresado.user.first_name} {obj.egresado.user.last_name}"
    egresado_nombre.short_description = 'Egresado'
    
    def encuesta_titulo(self, obj):
        return obj.encuesta.titulo
    encuesta_titulo.short_description = 'Encuesta'

# ====================================================================
# 5. Registro Final
# ====================================================================

# 🚨 Reemplazamos el registro de User por nuestro CustomUserAdmin
try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass # Ya está desregistrado o nunca lo estuvo

admin.site.register(User, CustomUserAdmin)
# 🚨 Nota: El EgresadoAdmin ya está registrado con el decorador @admin.register