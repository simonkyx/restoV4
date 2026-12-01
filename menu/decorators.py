from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import resolve_url
from django.utils import timezone

from .models import SesionUsuario


def sesion_activa_requerida(view_func):
    """
    Verifica que el usuario esté autenticado y tenga una sesión registrada
    en la base de datos (SesionUsuario) vigente y no revocada antes de
    permitir el acceso a una vista HTML protegida.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        login_url = resolve_url(settings.LOGIN_URL)

        if not request.user.is_authenticated:
            messages.warning(request, "Debes iniciar sesión para acceder a esta sección.")
            return redirect_to_login(request.get_full_path(), login_url=login_url)

        session_key = request.session.session_key
        if not session_key:
            auth_logout(request)
            request.session.flush()
            messages.warning(request, "Tu sesión no es válida. Inicia sesión nuevamente.")
            return redirect_to_login(request.get_full_path(), login_url=login_url)

        ahora = timezone.now()
        sesion = SesionUsuario.objects.filter(
            usuario=request.user,
            session_key=session_key,
            revocada=False,
            expira_en__gt=ahora,
        ).first()

        if not sesion:
            # Si existía una sesión marcada como no revocada pero ya expiró, la cerramos en BD
            SesionUsuario.objects.filter(
                usuario=request.user,
                session_key=session_key,
                revocada=False,
                expira_en__lte=ahora,
            ).update(revocada=True, revocada_en=ahora)

            auth_logout(request)
            request.session.flush()
            messages.warning(request, "Tu sesión ha expirado o fue cerrada. Inicia sesión nuevamente.")
            return redirect_to_login(request.get_full_path(), login_url=login_url)

        request.sesion_usuario = sesion
        return view_func(request, *args, **kwargs)

    return _wrapped_view