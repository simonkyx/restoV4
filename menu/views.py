from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login, logout as auth_logout
from django.contrib.auth.views import LoginView
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken

from .decorators import sesion_activa_requerida
from .forms import PlatoForm, RegistroForm
from .models import Plato, SesionUsuario


def _registrar_sesion_jwt(request, user):
    request.session.set_expiry(60 * 60 * 24 * 7)
    if not request.session.session_key:
        request.session.save()

    refresh = RefreshToken.for_user(user)
    access_token = refresh.access_token
    expira_en = timezone.now() + timedelta(days=7)

    SesionUsuario.objects.update_or_create(
        session_key=request.session.session_key,
        defaults={
            'usuario': user,
            'refresh_jti': str(refresh['jti']),
            'access_jti': str(access_token['jti']),
            'expira_en': expira_en,
            'revocada': False,
            'revocada_en': None,
        },
    )
    request.session['jwt_access'] = str(access_token)
    request.session['jwt_refresh'] = str(refresh)


class LoginConTokenView(LoginView):
    template_name = 'registration/login.html'

    def form_valid(self, form):
        response = super().form_valid(form)
        _registrar_sesion_jwt(self.request, form.get_user())
        return response


def logout_usuario(request):
    if request.user.is_authenticated and request.session.session_key:
        SesionUsuario.objects.filter(
            usuario=request.user,
            session_key=request.session.session_key,
            revocada=False,
        ).update(revocada=True, revocada_en=timezone.now())
    auth_logout(request)
    return redirect('home')


def home(request):
    return render(request, 'menu/home.html')


def registro(request):
    if request.user.is_authenticated:
        return redirect('lista_platos')
    if request.method == 'POST':
        form = RegistroForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            _registrar_sesion_jwt(request, user)
            messages.success(request, f"Cuenta creada. ¡Bienvenido, {user.username}!")
            return redirect('lista_platos')
    else:
        form = RegistroForm()
    return render(request, 'registration/registro.html', {'form': form})


@sesion_activa_requerida
def lista_platos(request):
    platos = Plato.objects.select_related('categoria').all()
    return render(request, 'menu/lista_platos.html', {'platos': platos})


@sesion_activa_requerida
def crear_plato(request):
    if request.method == 'POST':
        form = PlatoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Plato creado correctamente.")
            return redirect('lista_platos')
    else:
        form = PlatoForm()
    return render(request, 'menu/crear_plato.html', {'form': form})


@sesion_activa_requerida
def editar_plato(request, pk):
    plato = get_object_or_404(Plato, pk=pk)
    if request.method == 'POST':
        form = PlatoForm(request.POST, instance=plato)
        if form.is_valid():
            form.save()
            messages.success(request, "Plato actualizado correctamente.")
            return redirect('lista_platos')
    else:
        form = PlatoForm(instance=plato)
    return render(request, 'menu/editar_plato.html', {'form': form, 'plato': plato})


@sesion_activa_requerida
def eliminar_plato(request, pk):
    plato = get_object_or_404(Plato, pk=pk)
    if request.method == 'POST':
        plato.delete()
        messages.success(request, "Plato eliminado correctamente.")
        return redirect('lista_platos')
    return render(request, 'menu/eliminar_plato.html', {'plato': plato})