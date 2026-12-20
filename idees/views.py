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
from rest_framework.exceptions import ValidationError
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    OpenApiParameter,
    OpenApiResponse,
)
from drf_spectacular.types import OpenApiTypes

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

@extend_schema_view(
    get=extend_schema(
        summary="Consulter le mur des idées",
        description="Retourne les idées avec pagination et filtres.",
        parameters=[
            OpenApiParameter(
                name="categorie",
                type=OpenApiTypes.INT,
                location=OpenApiParameter.QUERY,
                required=False,
                description="Identifiant de la catégorie."
            ),
            OpenApiParameter(
                name="archivee",
                type=OpenApiTypes.BOOL,
                location=OpenApiParameter.QUERY,
                required=False,
                description="Afficher les idées archivées ou actives.",
                default=False
            ),
        ]
    ),
    post=extend_schema(
        summary="Publier une nouvelle idée",
        description=(
            "Si aucune catégorie n'est renseignée, "
            "l'IA détermine automatiquement la catégorie."
        )
    )
)
class IdeeListCreateView(IdeeQuerySetMixin, generics.ListCreateAPIView):
    """Permet de consulter le mur public et de publier une idée"""

    serializer_class = IdeeSerializer
    pagination_class = IdeePagination
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        """Filtre les idées selon leur statut d'archivage."""

        queryset = super().get_queryset()

        # Afficher les idées actives par défaut.
        archivee = self.request.query_params.get('archivee', 'false').lower()

        # Refuser les valeurs de filtrage invalides.
        if archivee not in ['true', 'false']:
            raise ValidationError({
                'archivee': 'Le paramètre doit être true ou false.'
            })

        queryset = queryset.filter(archivee=archivee == 'true')

        # Récupérer la catégorie sélectionnée dans le filtre du frontend.
        categorie_id = self.request.query_params.get('categorie')

        # Appliquer le filtre uniquement si une catégorie est renseignée.
        if categorie_id is not None:
            # Vérifier que l'identifiant est un entier positif valide.
            if (
                not categorie_id.isascii()
                or not categorie_id.isdigit()
                or len(categorie_id) > 19
                or not 1 <= int(categorie_id) <= 2**63 - 1
            ):
                raise ValidationError({
                    'categorie': "L'identifiant de la catégorie est invalide."
                })

            queryset = queryset.filter(categorie_id=int(categorie_id))

        return queryset

    def perform_create(self, serializer):
        """Associe automatiquement l'idée à l'utilisateur connecté"""
        serializer.save(auteur=self.request.user)


@extend_schema_view(
    get=extend_schema(
        summary="Consulter mes idées",
        description="Retourne les idées de l'utilisateur connecté.",
        parameters=[
            OpenApiParameter(
                name="archivee",
                type=OpenApiTypes.BOOL,
                location=OpenApiParameter.QUERY,
                required=False,
                description=(
                    "true pour les idées archivées, "
                    "false pour les idées actives. "
                    "Sans filtre, toutes les idées sont retournées."
                )
            ),
        ]
    )
)
class MesIdeesView(IdeeQuerySetMixin, generics.ListAPIView):
    """Retourne les publications de l'utilisateur connecté."""

    serializer_class = IdeeSerializer
    pagination_class = IdeePagination
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filtre les idées par auteur et éventuellement par statut."""

        # Récupérer uniquement les idées de l'utilisateur connecté.
        queryset = super().get_queryset().filter(
            auteur=self.request.user
        )

        archivee = self.request.query_params.get('archivee')

        # En l'absence de filtre, retourner toutes ses publications.
        if archivee is not None:
            if archivee.lower() not in ['true', 'false']:
                raise ValidationError({
                    'archivee': 'Le paramètre doit être true ou false.'
                })

            queryset = queryset.filter(
                archivee=archivee.lower() == 'true'
            )

        return queryset
    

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

    @extend_schema(
        summary="Ajouter un like à une idée",
        description="Permet à un utilisateur connecté de liker une idée active.",
        request=None,
        responses={
            201: OpenApiResponse(
                response=OpenApiTypes.OBJECT,
                description="Like ajouté avec succès."
            ),
            400: OpenApiResponse(description="Idée déjà likée."),
            401: OpenApiResponse(description="Authentification requise."),
            404: OpenApiResponse(description="Idée inexistante ou archivée."),
        }
    )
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

    @extend_schema(
        summary="Retirer un like",
        description="Permet à un utilisateur de retirer son propre like.",
        request=None,
        responses={
            204: OpenApiResponse(description="Like retiré avec succès."),
            401: OpenApiResponse(description="Authentification requise."),
            404: OpenApiResponse(description="Idée ou like introuvable."),
        }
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