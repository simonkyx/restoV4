import re

from rest_framework import serializers

from .models import Categoria, Plato

PATRON_NOMBRE_PLATO = re.compile(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9\s\-(),.]+$')
PATRON_NOMBRE_CATEGORIA = re.compile(r'^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$')


class CategoriaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categoria
        fields = ['id', 'nombre']

    def validate_nombre(self, value):
        nombre_limpio = (value or '').strip()
        if len(nombre_limpio) < 3:
            raise serializers.ValidationError("El nombre de la categoría debe tener al menos 3 caracteres.")
        if not PATRON_NOMBRE_CATEGORIA.match(nombre_limpio):
            raise serializers.ValidationError("El nombre de la categoría solo puede contener letras y espacios.")

        duplicadas = Categoria.objects.filter(nombre__iexact=nombre_limpio)
        if self.instance is not None:
            duplicadas = duplicadas.exclude(pk=self.instance.pk)
        if duplicadas.exists():
            raise serializers.ValidationError("Ya existe una categoría con ese nombre.")

        return nombre_limpio


class PlatoSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)

    class Meta:
        model = Plato
        fields = [
            'id',
            'nombre',
            'descripcion',
            'precio',
            'disponible',
            'categoria',
            'categoria_nombre',
        ]

    def validate_nombre(self, value):
        nombre_limpio = (value or '').strip()
        if len(nombre_limpio) < 3:
            raise serializers.ValidationError("El nombre del plato debe tener al menos 3 caracteres.")
        if not any(c.isalpha() for c in nombre_limpio):
            raise serializers.ValidationError("El nombre del plato debe contener letras válidas.")
        if not PATRON_NOMBRE_PLATO.match(nombre_limpio):
            raise serializers.ValidationError("El nombre del plato contiene caracteres no permitidos.")

        # Regla de negocio: no repetir platos (sin distinguir mayúsculas)
        duplicados = Plato.objects.filter(nombre__iexact=nombre_limpio)
        if self.instance is not None:
            duplicados = duplicados.exclude(pk=self.instance.pk)
        if duplicados.exists():
            raise serializers.ValidationError("Ya existe un plato con ese nombre.")

        return nombre_limpio

    def validate_precio(self, value):
        if value is None or isinstance(value, bool):
            raise serializers.ValidationError("El precio debe ser un número entero válido.")
        if value <= 0:
            raise serializers.ValidationError("El precio debe ser un número positivo mayor que 0.")
        if value > 1000000:
            raise serializers.ValidationError("El precio no puede superar $1.000.000.")
        return value

    def validate(self, attrs):
        disponible = attrs.get('disponible', getattr(self.instance, 'disponible', True))
        precio = attrs.get('precio', getattr(self.instance, 'precio', None))
        if disponible and precio is not None and precio <= 0:
            raise serializers.ValidationError(
                {"precio": "Un plato disponible debe tener un precio mayor que 0."}
            )
        return attrs