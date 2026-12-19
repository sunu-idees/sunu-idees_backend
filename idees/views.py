from django.db.models import Count, Exists, OuterRef, Value
from rest_framework import generics, status
from rest_framework.permissions import (
    AllowAny,
    IsAuthenticatedOrReadOnly,
    IsAuthenticated,
)
from .models import Categorie, Idee, Like
from .serializers import CategorieSerializer, IdeeSerializer
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from .permissions import IsAuthor
from rest_framework.pagination import PageNumberPagination


class CategorieListView(generics.ListAPIView):
    """Retourne la liste des catégories actives accessible à tous les visiteurs"""
    queryset = Categorie.objects.filter(is_active=True)
    serializer_class = CategorieSerializer
    permission_classes = [AllowAny]

    # Charger toutes les catégories en une seule requête pour les listes déroulantes
    pagination_class = None


class IdeeQuerySetMixin:
    """Centralise la récupération des idées publiques et de leurs statistiques"""

    def get_queryset(self):
        """Retourne les idées publiques avec leurs catégories et leurs likes"""

        user = self.request.user

        # Charger les catégories et compter les likes en une seule requête SQL.
        queryset = Idee.objects.select_related('categorie').annotate(
            nombre_likes=Count('likes')
        ).order_by('-created_at', '-id')

        # Vérifier si l'utilisateur connecté a déjà liké chaque idée.
        if user.is_authenticated:
            queryset = queryset.annotate(
                a_like=Exists(
                    Like.objects.filter(
                        idee_id=OuterRef('pk'),
                        utilisateur=user
                    )
                )
            )
        else:
            # Un visiteur non connecté ne peut pas avoir liké une idée.
            queryset = queryset.annotate(a_like=Value(False))

        return queryset


class IdeePagination(PageNumberPagination):
    """Limite l'affichage des idées à quatre publications par page."""

    page_size = 4


class IdeeListCreateView(IdeeQuerySetMixin, generics.ListCreateAPIView):
    """Permet de consulter le mur public et de publier une idée"""

    serializer_class = IdeeSerializer
    pagination_class = IdeePagination
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        """Filtre les idées selon leur statut d'archivage."""

        queryset = super().get_queryset()

        # Afficher les idées actives par défaut.
        archivee = self.request.query_params.get(
            'archivee', 'false'
        ).lower() == 'true'

        return queryset.filter(archivee=archivee)

    def perform_create(self, serializer):
        """Associe automatiquement l'idée à l'utilisateur connecté"""
        serializer.save(auteur=self.request.user)


class IdeeDetailView(
        IdeeQuerySetMixin,
        generics.RetrieveUpdateDestroyAPIView
    ):
    """Permet de consulter une idée et réserve sa modification
    et sa suppression à son auteur
    """

    serializer_class = IdeeSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsAuthor]


class LikeView(APIView):
    """Permet à un utilisateur connecté de liker ou de retirer son like"""

    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        """Ajoute un like à une idée non archivée."""

        idee = get_object_or_404(Idee, pk=pk, archivee=False)

        # Éviter qu'un utilisateur like plusieurs fois la même idée.
        like, created = Like.objects.get_or_create(
            utilisateur=request.user,
            idee=idee
        )

        if not created:
            return Response(
                {'message': 'Vous avez déjà liké cette idée.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {'message': 'Like ajouté avec succès.'},
            status=status.HTTP_201_CREATED
        )

    def delete(self, request, pk):
        """Supprime uniquement le like de l'utilisateur connecté."""

        idee = get_object_or_404(Idee, pk=pk, archivee=False)

        like = get_object_or_404(
            Like,
            utilisateur=request.user,
            idee=idee
        )

        like.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)