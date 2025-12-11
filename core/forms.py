from django import forms
from django.contrib.auth.models import User
from django.db import transaction
from .models import Egresado, Encuesta, Pregunta

# ====================================================================
# MIXIN DE ESTILOS
# ====================================================================

class TailwindMixin:
    """Aplica estilos base de Tailwind CSS a todos los campos del formulario."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            # Puedes ajustar esta clase según el tipo de campo si es necesario
            self.fields[field].widget.attrs.update({
                'class': 'w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 mb-2'
            })

# ====================================================================
# 1. FORMULARIO PARA CREAR EGRESADOS (ADMIN)
# ====================================================================

class AdminUserCreationForm(TailwindMixin, forms.Form):
    """
    Formulario para que el ADMIN cree un nuevo Usuario y su perfil Egresado asociado.
    Usa forms.Form para manejar la creación de dos modelos (User y Egresado).
    """
    # Campos para el modelo User
    dni = forms.CharField(max_length=8, label="DNI (Será el usuario y contraseña)", help_text="Usado como username y contraseña inicial.")
    nombres = forms.CharField(max_length=100, label="Nombres")
    apellidos = forms.CharField(max_length=100, label="Apellidos")
    email = forms.EmailField(label="Correo Electrónico")
    
    # Campos para el modelo Egresado
    telefono = forms.CharField(max_length=15, label="Teléfono")
    
    # Datos laborales iniciales
    empresa_actual = forms.CharField(max_length=100, required=False, label="Empresa Actual")
    cargo = forms.CharField(max_length=100, required=False, label="Cargo")

    def clean_dni(self):
        dni = self.cleaned_data.get('dni')
        if User.objects.filter(username=dni).exists():
            raise forms.ValidationError("Ya existe un usuario con este DNI.")
        if Egresado.objects.filter(dni=dni).exists():
            raise forms.ValidationError("Ya existe un perfil de egresado con este DNI.")
        return dni

    @transaction.atomic
    def save(self):
        """Crea el User y el Egresado en una única transacción."""
        data = self.cleaned_data
        
        # 1. Crear Usuario Django (User = DNI, Pass = DNI)
        user = User.objects.create_user(
            username=data['dni'],
            password=data['dni'], # Contraseña inicial es el DNI
            email=data['email'],
            first_name=data['nombres'],
            last_name=data['apellidos']
        )
        
        # 2. Crear Perfil Egresado asociado
        egresado = Egresado.objects.create(
            user=user,
            dni=data['dni'],
            telefono=data['telefono'],
            empresa_actual=data['empresa_actual'], # Corregido: Coincide con el campo del modelo
            cargo=data['cargo']
        )
        return egresado

# ====================================================================
# 2. FORMULARIO PARA EDITAR PERFIL (EGRESADO)
# ====================================================================

class EgresadoProfileForm(TailwindMixin, forms.ModelForm):
    """
    Formulario utilizado por el Egresado para editar su propia información,
    incluyendo los campos de enlaces.
    """
    class Meta:
        model = Egresado
        
        # 🔑 CAMPOS EDITABLES POR EL EGRESADO
        fields = [
            'dni', # Si el DNI es editable (Generalmente no se recomienda, pero se mantiene si lo necesitas)
            'telefono', 
            'linkedin_link', 
            'cv_pdf_link', 
            'empresa_actual', 
            'cargo', 
            'salario',
        ]
        
        # 🔑 Widgets para hacer campos de solo lectura si es necesario
        widgets = {
             # Ejemplo: Si el DNI no debe ser editado por el egresado
             'dni': forms.TextInput(attrs={'readonly': 'readonly'}),
        }
        
        # Opcional: Personalizar etiquetas
        labels = {
            'dni': 'DNI',
            'telefono': 'Número de Teléfono',
            'linkedin_link': 'Enlace a LinkedIn',
            'cv_pdf_link': 'Enlace a CV (PDF)',
            'empresa_actual': 'Empresa/Institución Actual',
            'cargo': 'Cargo/Ocupación Actual',
            'salario': 'Salario (Opcional)',
        }

# ====================================================================
# 3. FORMULARIO PARA CREAR ENCUESTA (ADMIN)
# ====================================================================

class CrearEncuestaForm(TailwindMixin, forms.ModelForm):
    """
    Formulario simple para crear la Encuesta (título y descripción).
    """
    class Meta:
        model = Encuesta
        fields = ['titulo', 'descripcion']

# ====================================================================
# 4. FORMULARIO DINÁMICO DE RESPUESTA (Solo Placeholder)
# ====================================================================

# Se mantiene el comentario: el formulario para responder encuestas
# es mejor generarlo dinámicamente en la vista.