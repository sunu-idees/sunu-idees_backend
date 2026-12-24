from django.urls import path
from .views import RegisterView, ProfileView, LoginView, csrf_token, RefreshView, LogoutView


urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('csrf/', csrf_token, name='csrf'),
    path('login/', LoginView.as_view(), name='login'),
    path('refresh/', RefreshView.as_view(), name='token_refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('profile/', ProfileView.as_view(), name='profile'),
]