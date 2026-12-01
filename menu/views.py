from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login, logout as auth_logout
from django.contrib.auth.views import LoginView
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .decorators import sesion_activa_requerida
from .forms import PlatoForm, RegistroForm
from .models import Plato, SesionUsuario

SESSION_DURATION_SECONDS = 60 * 60 * 24 * 7  # 7 días


def _registrar_sesion_jwt(request, user):
    request.session.set_expiry(SESSION_DURATION_SECONDS)
    if not request.session.session_key:
        request.session.save()

    refresh = RefreshToken.for_user(user)
    access_token = refresh.access_token
    expira_en = timezone.now() + timedelta(seconds=SESSION_DURATION_SECONDS)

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
    request.session.modified = True


def _revocar_sesion_actual(request):
    session_key = request.session.session_key
    refresh_raw = request.session.get('jwt_refresh')

    if refresh_raw:
        try:
            token = RefreshToken(refresh_raw)
            if hasattr(token, 'blacklist'):
                token.blacklist()
        except TokenError:
            pass

    if session_key:
        filtros = {'session_key': session_key, 'revocada': False}
        if request.user.is_authenticated:
            filtros['usuario'] = request.user
        SesionUsuario.objects.filter(**filtros).update(
            revocada=True,
            revocada_en=timezone.now(),
        )


class LoginConTokenView(LoginView):
    template_name = 'registration/login.html'
    redirect_authenticated_user = True

    def form_valid(self, form):
        user = form.get_user()
        login(self.request, user)
        _registrar_sesion_jwt(self.request, user)
        messages.success(self.request, f"Sesión iniciada como {user.username}.")
        return redirect(self.get_success_url())

    def form_invalid(self, form):
        messages.error(self.request, "Usuario o contraseña inválidos. Revisa tus credenciales.")
        return super().form_invalid(form)


def logout_usuario(request):
    _revocar_sesion_actual(request)
    auth_logout(request)
    messages.info(request, "Has cerrado sesión correctamente.")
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
        messages.error(request, "Por favor corrige los errores del formulario de registro.")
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
        messages.error(request, "No se pudo crear el plato. Revisa los datos ingresados.")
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
        messages.error(request, "No se pudo actualizar el plato. Revisa los datos ingresados.")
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