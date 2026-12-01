from datetime import timedelta

from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Categoria, Plato, SesionUsuario
from .serializers import CategoriaSerializer, PlatoSerializer


class LoginJWTView(APIView):
    """
    POST /api/token/
    Body: {"username": "...", "password": "..."}
    Genera Access Token y Refresh Token y registra la sesión en MySQL.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        username = (request.data.get('username') or '').strip()
        password = request.data.get('password') or ''

        if not username or not password:
            return Response(
                {"detail": "Debe proporcionar 'username' y 'password'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(request, username=username, password=password)
        if user is None:
            return Response(
                {"detail": "Credenciales inválidas."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        refresh = RefreshToken.for_user(user)
        access_token = refresh.access_token

        session_key = request.session.session_key
        if not session_key:
            request.session.save()
            session_key = request.session.session_key

        expira_en = timezone.now() + timedelta(days=7)
        SesionUsuario.objects.update_or_create(
            session_key=session_key,
            defaults={
                'usuario': user,
                'refresh_jti': str(refresh['jti']),
                'access_jti': str(access_token['jti']),
                'expira_en': expira_en,
                'revocada': False,
                'revocada_en': None,
            },
        )

        return Response(
            {
                'refresh': str(refresh),
                'access': str(access_token),
                'user_id': user.pk,
                'username': user.username,
                'session_key': session_key,
            },
            status=status.HTTP_200_OK,
        )


class RefreshJWTView(APIView):
    """
    POST /api/token/refresh/
    Body: {"refresh": "<refresh_token>"}
    Valida el refresh token y que la sesión en MySQL no esté revocada;
    entrega un nuevo Access Token.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        refresh_raw = request.data.get('refresh')
        if not refresh_raw:
            return Response(
                {"detail": "El campo 'refresh' es obligatorio."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            refresh = RefreshToken(refresh_raw)
        except TokenError:
            return Response(
                {"detail": "Refresh token inválido o vencido."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        refresh_jti = str(refresh.get('jti', ''))
        sesion = SesionUsuario.objects.filter(
            refresh_jti=refresh_jti,
            revocada=False,
            expira_en__gt=timezone.now(),
        ).first()

        if not sesion:
            return Response(
                {"detail": "La sesión asociada al refresh token ha sido revocada o expiró."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        new_access = refresh.access_token
        sesion.access_jti = str(new_access['jti'])
        sesion.save(update_fields=['access_jti'])

        return Response({'access': str(new_access)}, status=status.HTTP_200_OK)


class LogoutJWTView(APIView):
    """
    POST /api/token/logout/
    Revoca la sesión en MySQL (por refresh token o por session_key / usuario).
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_raw = request.data.get('refresh')
        revocados = 0

        if refresh_raw:
            try:
                refresh = RefreshToken(refresh_raw)
                jti = str(refresh.get('jti', ''))
                for sesion in SesionUsuario.objects.filter(usuario=request.user, refresh_jti=jti, revocada=False):
                    sesion.revocar()
                    revocados += 1
            except TokenError:
                return Response(
                    {"detail": "Refresh token inválido o vencido."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            for sesion in SesionUsuario.objects.filter(usuario=request.user, revocada=False):
                sesion.revocar()
                revocados += 1

        return Response(
            {"detail": "Sesión revocada correctamente.", "sesiones_revocadas": revocados},
            status=status.HTTP_200_OK,
        )


class PlatoViewSet(viewsets.ModelViewSet):
    """CRUD completo de platos sobre MySQL (GET, POST, PUT, PATCH, DELETE)."""

    queryset = Plato.objects.select_related('categoria').all().order_by('id')
    serializer_class = PlatoSerializer
    permission_classes = [IsAuthenticated]


class CategoriaViewSet(viewsets.ModelViewSet):
    """CRUD completo de categorías sobre MySQL."""

    queryset = Categoria.objects.all().order_by('id')
    serializer_class = CategoriaSerializer
    permission_classes = [IsAuthenticated]