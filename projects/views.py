"""
Vistas para la aplicación de proyectos.
"""

from rest_framework import viewsets, permissions
from rest_framework.permissions import SAFE_METHODS
from .models import Project, ProjectCollaboration
from .serializers import ProjectSerializer, ProjectCollaborationSerializer
from django.contrib.auth import get_user_model
from uuid import UUID as _UUID
from django.db import models
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status


class ProjectViewSet(viewsets.ModelViewSet):
    """
    ViewSet para el modelo Project.
    """
    serializer_class = ProjectSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """Obtener proyectos visibles para el usuario.
        - Lectura (GET/HEAD/OPTIONS): proyectos propios o donde es colaborador
        - Escritura (POST/PUT/PATCH/DELETE): solo proyectos propios
        """
        user = self.request.user
        base_qs = Project.objects.filter(is_deleted=False).select_related('parent')
        if self.request.method in SAFE_METHODS:
            return base_qs.filter(
                models.Q(owner=user) | models.Q(projectcollaboration__user=user)
            ).distinct()
        # Escritura: owner o colaboradores con permiso admin/editor
        return base_qs.filter(
            models.Q(owner=user) |
            models.Q(projectcollaboration__user=user, projectcollaboration__permission__in=['admin', 'editor'])
        ).distinct()

    def perform_create(self, serializer):
        """Asignar el usuario actual como propietario."""
        serializer.save(owner=self.request.user)

    def perform_update(self, serializer):
        project = self.get_object()
        user = self.request.user
        allowed = (
            project.owner_id == user.id or
            ProjectCollaboration.objects.filter(
                project=project, user=user, permission__in=['admin', 'editor']
            ).exists()
        )
        if not allowed:
            return Response({'detail': 'No autorizado'}, status=status.HTTP_403_FORBIDDEN)
        serializer.save()

    def perform_destroy(self, instance):
        """Soft delete en lugar de eliminar permanentemente."""
        user = self.request.user
        allowed = (
            instance.owner_id == user.id or
            ProjectCollaboration.objects.filter(
                project=instance, user=user, permission__in=['admin']
            ).exists()
        )
        if not allowed:
            return Response({'detail': 'No autorizado'}, status=status.HTTP_403_FORBIDDEN)
        instance.is_deleted = True
        instance.deleted_at = timezone.now()
        instance.save()

    @action(detail=False, methods=['get'])
    def trash(self, request):
        """Obtener proyectos eliminados (en papelera)."""
        projects = Project.objects.filter(
            owner=request.user,
            is_deleted=True
        ).select_related('parent')
        serializer = self.get_serializer(projects, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def restore(self, request, pk=None):
        """Restaurar proyecto desde la papelera."""
        try:
            project = Project.objects.filter(
                id=pk,
                owner=request.user,
                is_deleted=True
            ).first()
            if project:
                project.is_deleted = False
                project.deleted_at = None
                project.save()
                serializer = self.get_serializer(project)
                return Response(serializer.data)
            else:
                return Response(
                    {'error': 'Proyecto no encontrado'},
                    status=status.HTTP_404_NOT_FOUND
                )
        except Exception as e:
            return Response(
                {'error': f'Error al restaurar proyecto: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['delete'])
    def permanent_delete(self, request, pk=None):
        """Eliminar permanentemente desde la papelera."""
        try:
            project = Project.objects.filter(
                id=pk,
                owner=request.user,
                is_deleted=True
            ).first()
            if project:
                project.delete()  # Eliminación permanente
                return Response(status=status.HTTP_204_NO_CONTENT)
            else:
                return Response(
                    {'error': 'Proyecto no encontrado'},
                    status=status.HTTP_404_NOT_FOUND
                )
        except Exception as e:
            return Response(
                {'error': f'Error al eliminar proyecto: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            ) 

    @action(detail=True, methods=['get', 'post', 'delete'], url_path='collaborators')
    def collaborators(self, request, pk=None):
        """Gestionar colaboradores del proyecto (solo owner)."""
        project = self.get_object()
        if project.owner != request.user:
            return Response({'detail': 'No autorizado'}, status=status.HTTP_403_FORBIDDEN)

        if request.method == 'GET':
            qs = ProjectCollaboration.objects.filter(project=project).select_related('user')
            return Response(ProjectCollaborationSerializer(qs, many=True).data)

        if request.method == 'POST':
            # aceptar user (UUID), user_email o email
            User = get_user_model()
            user_ident = request.data.get('user') or request.data.get('user_email') or request.data.get('email')
            permission = request.data.get('permission', 'viewer')
            if not user_ident:
                return Response({'detail': 'user o email requerido'}, status=status.HTTP_400_BAD_REQUEST)
            user_obj = None
            # intentar por UUID
            try:
                uid = _UUID(str(user_ident))
                user_obj = User.objects.filter(id=uid).first()
            except Exception:
                user_obj = None
            # si no es UUID, intentar por email o username
            if user_obj is None:
                if '@' in str(user_ident):
                    user_obj = User.objects.filter(email=str(user_ident)).first()
                else:
                    user_obj = User.objects.filter(username=str(user_ident)).first()
            if user_obj is None:
                return Response({'detail': 'Usuario no encontrado'}, status=status.HTTP_404_NOT_FOUND)
            collab, created = ProjectCollaboration.objects.get_or_create(
                project=project, user=user_obj, defaults={'permission': permission}
            )
            if not created:
                collab.permission = permission
                collab.save(update_fields=['permission'])
            return Response(ProjectCollaborationSerializer(collab).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

        if request.method == 'DELETE':
            User = get_user_model()
            user_ident = request.data.get('user') or request.data.get('user_email') or request.data.get('email')
            if not user_ident:
                return Response({'detail': 'user o email requerido'}, status=status.HTTP_400_BAD_REQUEST)
            qs = ProjectCollaboration.objects.filter(project=project)
            # eliminar por UUID/email/username
            try:
                uid = _UUID(str(user_ident))
                qs = qs.filter(user_id=uid)
            except Exception:
                if '@' in str(user_ident):
                    qs = qs.filter(user__email=str(user_ident))
                else:
                    qs = qs.filter(user__username=str(user_ident))
            deleted, _ = qs.delete()
            if deleted == 0:
                return Response({'detail': 'Colaborador no encontrado'}, status=status.HTTP_404_NOT_FOUND)
            return Response(status=status.HTTP_204_NO_CONTENT)