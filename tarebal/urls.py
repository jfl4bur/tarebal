"""
URLs principales de Tarebal.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect
from django.views.generic import TemplateView
from .api_views import trash_aggregated

# Simplified import for drf_spectacular views
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

def home(request):
    """Página principal que redirige al frontend."""
    return redirect('dashboard')

urlpatterns = [
    path('', home, name='home'), # Redirect to frontend
    path('admin/', admin.site.urls),

    # API URLs
    path('api/', include('accounts.urls')),
    path('api/', include('projects.urls')),
    path('api/', include('tasks.urls')),
    path('api/', include('tasks.sync_urls')),
    path('api/trash/', trash_aggregated, name='trash-aggregated'),

    # Frontend URLs
    path('test/', TemplateView.as_view(template_name='frontend/test.html'), name='test'),
    path('dashboard/', TemplateView.as_view(template_name='frontend/dashboard.html'), name='dashboard'),
    path('projects/', TemplateView.as_view(template_name='frontend/projects.html'), name='projects'),
    path('tasks/', TemplateView.as_view(template_name='frontend/tasks.html'), name='tasks'),
    path('trash/', TemplateView.as_view(template_name='frontend/trash.html'), name='trash'),

    # JWT URLs
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # API Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    # Removed other app includes like comments, attachments, etc.
]

# Servir archivos estáticos y media en desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) 