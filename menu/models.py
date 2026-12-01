from django.conf import settings
from django.core.validators import (
    MaxValueValidator,
    MinLengthValidator,
    MinValueValidator,
    RegexValidator,
)
from django.db import models
from django.utils import timezone


solo_letras_categoria = RegexValidator(
    regex=r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$',
    message="El nombre de la categoría solo puede contener letras y espacios.",
)

nombre_plato_valido = RegexValidator(
    regex=r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9\s\-(),.]+$',
    message="El nombre del plato contiene caracteres no permitidos.",
)


class Categoria(models.Model):
    nombre = models.CharField(
        max_length=50,
        unique=True,
        validators=[
            MinLengthValidator(3, message="El nombre debe tener al menos 3 caracteres."),
            solo_letras_categoria,
        ],
    )

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class Plato(models.Model):
    nombre = models.CharField(
        max_length=100,
        validators=[
            MinLengthValidator(3, message="El nombre debe tener al menos 3 caracteres."),
            nombre_plato_valido,
        ],
    )
    descripcion = models.TextField(blank=True, max_length=500)
    precio = models.IntegerField(
        validators=[
            MinValueValidator(1, message="El precio debe ser mayor que 0."),
            MaxValueValidator(1000000, message="El precio no puede superar $1.000.000."),
        ]
    )
    disponible = models.BooleanField(default=True)
    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='platos',
    )

    class Meta:
        ordering = ['nombre']

    def __str__(self):
        return self.nombre


class SesionUsuario(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sesiones_registradas',
    )
    session_key = models.CharField(max_length=64, unique=True)
    refresh_jti = models.CharField(max_length=255, blank=True, default='', db_index=True)
    access_jti = models.CharField(max_length=255, blank=True, default='', db_index=True)
    creada_en = models.DateTimeField(auto_now_add=True)
    expira_en = models.DateTimeField()
    revocada = models.BooleanField(default=False)
    revocada_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-creada_en']

    @property
    def esta_vigente(self):
        return not self.revocada and self.expira_en > timezone.now()

    def revocar(self):
        if not self.revocada:
            self.revocada = True
            self.revocada_en = timezone.now()
            self.save(update_fields=['revocada', 'revocada_en'])

    def save(self, *args, **kwargs):
        if self.revocada and self.revocada_en is None:
            self.revocada_en = timezone.now()
        elif not self.revocada:
            self.revocada_en = None
        super().save(*args, **kwargs)

    def __str__(self):
        estado = "Revocada" if self.revocada else ("Activa" if self.esta_vigente else "Expirada")
        return f"{self.usuario.username} - {estado} ({self.session_key[:8]}...)"