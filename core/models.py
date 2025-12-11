import uuid
from django.db import models
from django.contrib.auth.models import User

# Egresado: Perfil del usuario (Administrado por el Admin)
class Egresado(models.Model):
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        related_name='perfil', 
        verbose_name="Usuario Asociado"
    )
    
    # Datos básicos
    dni = models.CharField(max_length=20, verbose_name="DNI") # Quitamos unique=True para simplificar DNI/Contraseña
    telefono = models.CharField(max_length=15, verbose_name="Teléfono", blank=True, null=True)
    
    # Enlaces
    linkedin_link = models.URLField(max_length=200, blank=True, null=True, verbose_name="Enlace de LinkedIn")
    cv_pdf_link = models.URLField(max_length=200, blank=True, null=True, verbose_name="Enlace a CV (PDF)")
    
    # Datos Laborales (HU02)
    empresa_actual = models.CharField(max_length=100, blank=True, null=True, verbose_name="Empresa Actual")
    cargo = models.CharField(max_length=100, blank=True, null=True, verbose_name="Cargo")
    salario = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True, verbose_name="Salario")
    
    class Meta:
        verbose_name = "Egresado"
        verbose_name_plural = "Egresados"
        
    def __str__(self):
        return f"Perfil de: {self.user.get_full_name() or self.user.username}"

# Encuesta: Contenedor de preguntas
class Encuesta(models.Model):
    titulo = models.CharField(max_length=200)
    descripcion = models.TextField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    link_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    activa = models.BooleanField(default=True)

    def __str__(self):
        return self.titulo

# Pregunta: Soporte para diferentes tipos de campo (Constructor de Forms)
class Pregunta(models.Model):
    TIPO_OPCIONES = [
        ('text', 'Respuesta Abierta (Texto Largo)'),
        ('short_text', 'Respuesta Corta'),
        ('choice', 'Opción Múltiple'),
    ]

    encuesta = models.ForeignKey(Encuesta, related_name='preguntas', on_delete=models.CASCADE)
    orden = models.IntegerField(default=1) 
    texto_pregunta = models.CharField(max_length=300)
    tipo_pregunta = models.CharField(max_length=20, choices=TIPO_OPCIONES, default='text')

    def __str__(self):
        return f"{self.orden}. {self.texto_pregunta} ({self.tipo_pregunta})"
    
    class Meta:
        ordering = ['orden'] 

# Opciones para preguntas de opción múltiple
class Opcion(models.Model):
    pregunta = models.ForeignKey(Pregunta, related_name='opciones', on_delete=models.CASCADE)
    texto_opcion = models.CharField(max_length=150)

    def __str__(self):
        return self.texto_opcion

# Respuesta: Almacena la respuesta del egresado
class Respuesta(models.Model):
    encuesta = models.ForeignKey(Encuesta, on_delete=models.CASCADE)
    pregunta = models.ForeignKey(Pregunta, on_delete=models.CASCADE)
    egresado = models.ForeignKey(Egresado, on_delete=models.CASCADE)
    texto_respuesta = models.TextField() # Almacena texto o la opción elegida
    fecha_respuesta = models.DateTimeField(auto_now_add=True)

# Notificacion: Alerta en el panel del egresado (HU03)
class Notificacion(models.Model):
    egresado = models.ForeignKey(Egresado, on_delete=models.CASCADE, related_name='notificaciones')
    titulo = models.CharField(max_length=100, default="Aviso del Sistema")
    mensaje = models.TextField()
    fecha_envio = models.DateTimeField(auto_now_add=True)
    leido = models.BooleanField(default=False)

    def __str__(self):
        return f"Alerta para {self.egresado.user.username}"

# Envío Dirigido: Define a qué egresado se le debe enviar una encuesta
class EnvioEncuesta(models.Model):
    encuesta = models.ForeignKey(Encuesta, on_delete=models.CASCADE)
    egresado = models.ForeignKey(Egresado, on_delete=models.CASCADE)
    enviado = models.BooleanField(default=False)
    fecha_envio = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Envío de {self.encuesta.titulo} a {self.egresado.user.username}"
    
    class Meta:
        verbose_name = "Envío de Encuesta"
        verbose_name_plural = "Envíos de Encuestas"