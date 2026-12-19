from django.urls import path
from .views import (
    CategorieListView,
    IdeeListCreateView,
    IdeeDetailView,
    LikeView,
    MesIdeesView
)

urlpatterns = [
    path('categories/', CategorieListView.as_view(), name='categories'),
    path('idees/', IdeeListCreateView.as_view(), name='idee-list-create'),
    path('idees/<int:pk>/like/', LikeView.as_view(), name='idee-like'),
    path('idees/<int:pk>/', IdeeDetailView.as_view(), name='idee-detail'),
    path('mes-idees/', MesIdeesView.as_view(), name='mes-idees'),
]