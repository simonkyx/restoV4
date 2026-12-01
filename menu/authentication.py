from django.utils import timezone
from rest_framework import exceptions
from rest_framework_simplejwt.authentication import JWTAuthentication

from .models import SesionUsuario


class SesionActivaJWTAuthentication(JWTAuthentication):
    """
    Valida el JWT y exige que el usuario tenga una SesionUsuario vigente
    y no revocada en MySQL. Si fue revocada o expiró, responde 401.
    """

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is None:
            return None

        user, validated_token = result
        jti = validated_token.get('jti')

        sesion_activa = SesionUsuario.objects.filter(
            usuario=user,
            revocada=False,
            expira_en__gt=timezone.now(),
        )
        if jti:
            sesion_activa = sesion_activa.filter(access_jti=jti)

        if not sesion_activa.exists():
            # Respaldo por si el access token fue renovado vía refresh_jti
            sesion_por_usuario = SesionUsuario.objects.filter(
                usuario=user,
                revocada=False,
                expira_en__gt=timezone.now(),
            ).exists()
            if not sesion_por_usuario:
                raise exceptions.AuthenticationFailed(
                    "La sesión asociada a este token está revocada o vencida."
                )

        return user, validated_token