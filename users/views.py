from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from .serializers import RegisterSerializer, ProfileSerializer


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