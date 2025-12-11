from django.db import models

# Create your models here.
import uuid
from django.db import models
from django.contrib.auth.models import User

class Egresado(models.Model):
    # Relación uno a uno con el usuario de Django
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        related_name='perfil', 
        verbose_name="Usuario Asociado"
    )
    
    dni = models.CharField(max_length=8, unique=True, verbose_name="DNI")
    telefono = models.CharField(max_length=15, verbose_name="Teléfono")
    
    # --- Campos para Enlaces (Editable por Admin) ---
    linkedin_link = models.URLField(
        max_length=200, 
        blank=True, 
        null=True, 
        verbose_name="Enlace de LinkedIn"
    )
    cv_pdf_link = models.URLField(
        max_length=200, 
        blank=True, 
        null=True, 
        verbose_name="Enlace a CV (PDF)"
    )
    
    # --- Datos Laborales (Llenados por el Admin) ---
    empresa_actual = models.CharField(
        max_length=100, 
        blank=True, 
        null=True,
        verbose_name="Empresa Actual"
    )
    cargo = models.CharField(
        max_length=100, 
        blank=True, 
        null=True,
        verbose_name="Cargo"
    )
    salario = models.DecimalField(
        max_digits=10, 
        decimal_places=2, 
        blank=True, 
        null=True,
        verbose_name="Salario"
    )
    
    class Meta:
        verbose_name = "Egresado"
        verbose_name_plural = "Egresados"
        
    def __str__(self):
        # Muestra el nombre y apellido del usuario asociado
        return f"Perfil de: {self.user.get_full_name() or self.user.username}"


# La Encuesta creada por el Admin
class Encuesta(models.Model):
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    # ID único para el link (ej: encuesta/550e8400-e29b...)
    link_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    activa = models.BooleanField(default=True)

    def __str__(self):
        return self.titulo

# Preguntas de la encuesta
class Pregunta(models.Model):
    encuesta = models.ForeignKey(Encuesta, related_name='preguntas', on_delete=models.CASCADE)
    texto_pregunta = models.CharField(max_length=300)

    def __str__(self):
        return self.texto_pregunta

# Respuestas del Egresado
class Respuesta(models.Model):
    encuesta = models.ForeignKey(Encuesta, on_delete=models.CASCADE)
    pregunta = models.ForeignKey(Pregunta, on_delete=models.CASCADE)
    egresado = models.ForeignKey(Egresado, on_delete=models.CASCADE)
    texto_respuesta = models.TextField()
    fecha_respuesta = models.DateTimeField(auto_now_add=True)