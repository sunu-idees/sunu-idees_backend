from rest_framework import generics, serializers
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework.permissions import AllowAny, IsAuthenticated
from .serializers import RegisterSerializer, ProfileSerializer

from django.conf import settings
from django.http import JsonResponse
from django.middleware.csrf import get_token, rotate_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

class RegisterView(generics.CreateAPIView):
    """Permet aux visiteurs de créer un compte utilisateur"""
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class ProfileView(generics.RetrieveAPIView):
    """Permet à un utilisateur authentifié de consulter son propre profil"""
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        """Retourne l'utilisateur identifié par le jeton JWT"""

        # Empêcher la consultation d'un autre profil via un identifiant fourni dans l'URL
        return self.request.user

@never_cache
@require_GET
def csrf_token(request):
    """Fournit le token CSRF nécessaire aux requêtes du frontend."""
    return JsonResponse({
        'csrfToken': get_token(request)
    })

@method_decorator(csrf_protect, name='dispatch')
@method_decorator(never_cache, name='dispatch')
class LoginView(TokenObtainPairView):
    """Authentifie l'utilisateur et protège le refresh token."""

    def post(self, request, *args, **kwargs):

        # Conserver la validation des identifiants de SimpleJWT.
        response = super().post(request, *args, **kwargs)

        # Retirer le refresh token de la réponse JSON.
        refresh_token = response.data.pop('refresh', None)

        if refresh_token:
            # Renouveler le token CSRF après authentification.
            rotate_token(request)

            # Enregistrer le refresh token dans un cookie HttpOnly.
            response.set_cookie(
                value=refresh_token,
                **settings.JWT_REFRESH_COOKIE
            )

        return response

@method_decorator(csrf_protect, name='dispatch')
@method_decorator(never_cache, name='dispatch')
class RefreshView(TokenRefreshView):
    """Renouvelle les tokens JWT à partir du cookie HttpOnly."""

    def post(self, request, *args, **kwargs):

        # Récupérer le refresh token depuis le cookie.
        refresh_token = request.COOKIES.get(
            settings.JWT_REFRESH_COOKIE['key']
        )

        # Vérifier la présence du cookie.
        if not refresh_token:
            raise InvalidToken("Session absente ou expirée.")

        # Transmettre le refresh token au serializer de SimpleJWT.
        serializer = self.get_serializer(
            data={'refresh': refresh_token}
        )

        try:
            serializer.is_valid(raise_exception=True)

        except TokenError as erreur:
            raise InvalidToken(
                "Session invalide ou expirée."
            ) from erreur

        # Récupérer les nouveaux tokens.
        tokens = serializer.validated_data

        # Retourner uniquement le nouveau token d'accès.
        response = Response({
            'access': tokens['access']
        })

        # Remplacer le cookie en cas de rotation du refresh token.
        if 'refresh' in tokens:
            response.set_cookie(
                value=tokens['refresh'],
                **settings.JWT_REFRESH_COOKIE
            )

        return response

@method_decorator(csrf_protect, name='dispatch')
@method_decorator(never_cache, name='dispatch')
class LogoutView(APIView):
    """Révoque le refresh token et supprime le cookie HttpOnly."""

    authentication_classes = []
    permission_classes = [AllowAny]
    @extend_schema(
        request=None,
        responses={
            200: inline_serializer(
                name="LogoutResponse",
                fields={"message": serializers.CharField()},
            ),
        },
    )
    def post(self, request, *args, **kwargs):

        # Récupérer le refresh token depuis le cookie.
        refresh_token = request.COOKIES.get(
            settings.JWT_REFRESH_COOKIE['key']
        )

        if refresh_token:
            try:
                # Ajouter le refresh token à la liste noire.
                token = RefreshToken(refresh_token)
                token.blacklist()

            except TokenError:
                # Le token est déjà révoqué, expiré ou invalide.
                pass

        # Préparer la réponse de déconnexion.
        response = Response({
            'message': 'Déconnexion réussie.'
        })

        # Supprimer le cookie du navigateur.
        response.delete_cookie(
            key=settings.JWT_REFRESH_COOKIE['key'],
            path=settings.JWT_REFRESH_COOKIE['path'],
            samesite=settings.JWT_REFRESH_COOKIE['samesite']
        )

        return response