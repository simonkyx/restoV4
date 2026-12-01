from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .api_views import (
    CategoriaViewSet,
    LoginJWTView,
    LogoutJWTView,
    PlatoViewSet,
    RefreshJWTView,
)

router = DefaultRouter()
router.register('platos', PlatoViewSet, basename='api-plato')
router.register('categorias', CategoriaViewSet, basename='api-categoria')

urlpatterns = [
    # Autenticación JWT y gestión de sesión
    path('token/', LoginJWTView.as_view(), name='api-token'),
    path('token/refresh/', RefreshJWTView.as_view(), name='api-token-refresh'),
    path('token/logout/', LogoutJWTView.as_view(), name='api-token-logout'),
    # Recursos REST (GET, POST, PUT, PATCH, DELETE)
    path('', include(router.urls)),
]