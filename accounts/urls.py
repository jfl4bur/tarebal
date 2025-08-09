"""
URLs para la aplicación de cuentas.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet, UserProfileViewSet, TeamViewSet, UserInvitationViewSet,
    UserRegistrationView, CurrentUserView
)

router = DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'profiles', UserProfileViewSet)
router.register(r'teams', TeamViewSet)
router.register(r'invitations', UserInvitationViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('register/', UserRegistrationView.as_view(), name='user-registration'),
    path('profile/', CurrentUserView.as_view(), name='current-user-profile'),
] 