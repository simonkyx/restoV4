from functools import wraps

from django.conf import settings
from django.contrib.auth import logout as auth_logout
from django.shortcuts import redirect
from django.utils import timezone

from .models import SesionUsuario


def sesion_activa_requerida(view_func):
    """
    Verifica que el usuario esté autenticado y tenga una sesión registrada
    en MySQL (SesionUsuario) vigente y no revocada antes de entrar a la vista HTML.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(settings.LOGIN_URL)

        session_key = request.session.session_key
        if not session_key:
            auth_logout(request)
            return redirect(settings.LOGIN_URL)

        sesion = SesionUsuario.objects.filter(
            usuario=request.user,
            session_key=session_key,
            revocada=False,
            expira_en__gt=timezone.now(),
        ).first()

        if not sesion:
            auth_logout(request)
            return redirect(settings.LOGIN_URL)

        request.sesion_usuario = sesion
        return view_func(request, *args, **kwargs)

    return _wrapped_view