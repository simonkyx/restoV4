from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Plato


class PlatoForm(forms.ModelForm):
    class Meta:
        model = Plato
        fields = ['nombre', 'descripcion', 'precio', 'categoria', 'disponible']
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Lomo a lo Pobre o Combo 2',
                'required': 'required',
                'pattern': r'[a-zA-ZáéíóúÁÉÍÓÚñÑ0-9\s\-(),.]+',
                'title': 'Usa letras, números, espacios o signos básicos (- , ( ) .)',
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descripción del plato',
            }),
            'precio': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: 12000',
                'min': '1',
                'max': '1000000',
                'required': 'required',
            }),
            'categoria': forms.Select(attrs={'class': 'form-select'}),
            'disponible': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_nombre(self):
        nombre = (self.cleaned_data.get('nombre') or '').strip()
        if len(nombre) < 3:
            raise forms.ValidationError("El nombre del plato debe tener al menos 3 caracteres.")
        if not any(c.isalpha() for c in nombre):
            raise forms.ValidationError("El nombre del plato debe contener letras válidas.")

        # Regla de negocio: no repetir platos (sin distinguir mayúsculas)
        duplicados = Plato.objects.filter(nombre__iexact=nombre)
        if self.instance.pk:
            duplicados = duplicados.exclude(pk=self.instance.pk)
        if duplicados.exists():
            raise forms.ValidationError("Ya existe un plato con ese nombre.")
        return nombre

    def clean_precio(self):
        precio = self.cleaned_data.get('precio')
        if precio is None or isinstance(precio, bool) or precio <= 0:
            raise forms.ValidationError("El precio debe ser un número positivo mayor que 0.")
        if precio > 1000000:
            raise forms.ValidationError("El precio no puede superar $1.000.000.")
        return precio

    def clean(self):
        cleaned_data = super().clean()
        disponible = cleaned_data.get('disponible')
        precio = cleaned_data.get('precio')
        if disponible and precio is not None and precio <= 0:
            self.add_error('precio', "Un plato disponible debe tener un precio mayor que 0.")
        return cleaned_data


class RegistroForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Correo electrónico")

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            existing_classes = field.widget.attrs.get('class', '')
            if 'form-control' not in existing_classes:
                field.widget.attrs['class'] = f"{existing_classes} form-control".strip()

    def clean_username(self):
        username = (self.cleaned_data.get('username') or '').strip()
        if not username:
            raise forms.ValidationError("El nombre de usuario es obligatorio.")
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Ya existe un usuario con ese nombre de usuario.")
        return username

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if not email:
            raise forms.ValidationError("El correo electrónico es obligatorio.")
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe un usuario con ese correo.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['username']
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
        return user