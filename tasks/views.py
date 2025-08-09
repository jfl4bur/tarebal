"""
Vistas para la aplicación de tareas.
"""

from rest_framework import viewsets, permissions
from .models import Task, TaskComment, TaskAttachment
from .serializers import TaskSerializer, TaskCommentSerializer, TaskAttachmentSerializer
from rest_framework.parsers import MultiPartParser, FormParser
from django.db import models
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from .services import RecurringTaskService, TaskDependencyService, TaskAutomationService


class IsTaskCreatorOrProjectAdminOrEditor(permissions.BasePermission):
    """Permite crear/editar tareas si es creador o tiene permisos de admin/editor en el proyecto."""
    
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return True  # La validación específica se hace en perform_create/update
    
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        
        user = request.user
        from projects.models import ProjectCollaboration
        
        # El creador siempre puede editar
        if obj.created_by == user:
            return True
        
        # Si tiene proyecto, verificar permisos del proyecto
        if obj.project:
            # Owner del proyecto puede editar
            if obj.project.owner == user:
                return True
            
            # Colaboradores con permisos admin/editor pueden editar
            collaboration = ProjectCollaboration.objects.filter(
                project=obj.project, user=user
            ).first()
            if collaboration and collaboration.permission in ['admin', 'editor']:
                return True
        
        return False


class IsTaskCreatorOrProjectAdmin(permissions.BasePermission):
    """Permite eliminar tareas si es creador o tiene permisos de admin en el proyecto."""
    
    def has_object_permission(self, request, view, obj):
        if request.method not in ['DELETE']:
            return True
        
        user = request.user
        from projects.models import ProjectCollaboration
        
        # El creador siempre puede eliminar
        if obj.created_by == user:
            return True
        
        # Si tiene proyecto, verificar permisos del proyecto
        if obj.project:
            # Owner del proyecto puede eliminar
            if obj.project.owner == user:
                return True
            
            # Solo colaboradores con permisos admin pueden eliminar
            collaboration = ProjectCollaboration.objects.filter(
                project=obj.project, user=user
            ).first()
            if collaboration and collaboration.permission == 'admin':
                return True
        
        return False


class TaskViewSet(viewsets.ModelViewSet):
    """
    ViewSet para el modelo Task.
    """
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated, IsTaskCreatorOrProjectAdminOrEditor]

    def get_queryset(self):
        """Obtener queryset filtrado por usuario y elementos no eliminados."""
        from projects.models import ProjectCollaboration
        
        # Obtener proyectos donde el usuario es colaborador
        user_projects = ProjectCollaboration.objects.filter(
            user=self.request.user
        ).values_list('project_id', flat=True)
        
        return Task.objects.filter(
            models.Q(created_by=self.request.user) | 
            models.Q(assigned_to=self.request.user) |
            models.Q(project__owner=self.request.user) |
            models.Q(project_id__in=user_projects),
            is_deleted=False
        ).select_related('project', 'assigned_to', 'created_by')

    def perform_create(self, serializer):
        """Asignar el usuario actual como creador y validar permisos sobre el proyecto."""
        user = self.request.user
        project = serializer.validated_data.get('project')
        if project is not None:
            from projects.models import ProjectCollaboration
            allowed = (
                project.owner_id == user.id or
                ProjectCollaboration.objects.filter(
                    project=project, user=user, permission__in=['admin', 'editor']
                ).exists()
            )
            if not allowed:
                return Response({'detail': 'No autorizado para crear tareas en este proyecto'}, status=status.HTTP_403_FORBIDDEN)
        serializer.save(created_by=user)

    def perform_destroy(self, instance):
        """Soft delete en lugar de eliminar permanentemente (validando permisos)."""
        user = self.request.user
        from projects.models import ProjectCollaboration
        allowed = (
            instance.created_by_id == user.id or
            (instance.project and (
                instance.project.owner_id == user.id or
                ProjectCollaboration.objects.filter(
                    project=instance.project, user=user, permission__in=['admin']
                ).exists()
            ))
        )
        if not allowed:
            return Response({'detail': 'No autorizado para eliminar esta tarea'}, status=status.HTTP_403_FORBIDDEN)
        instance.is_deleted = True
        instance.deleted_at = timezone.now()
        instance.save()

    @action(detail=False, methods=['get'])
    def trash(self, request):
        """Obtener tareas eliminadas (en papelera)."""
        tasks = Task.objects.filter(
            models.Q(created_by=request.user) | models.Q(assigned_to=request.user),
            is_deleted=True
        ).select_related('project', 'assigned_to', 'created_by')
        serializer = self.get_serializer(tasks, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def restore(self, request, pk=None):
        """Restaurar tarea desde la papelera."""
        try:
            task = Task.objects.filter(
                id=pk,
                is_deleted=True
            ).filter(
                models.Q(created_by=request.user) | models.Q(assigned_to=request.user)
            ).first()
            if task:
                task.is_deleted = False
                task.deleted_at = None
                task.save()
                serializer = self.get_serializer(task)
                return Response(serializer.data)
            else:
                return Response(
                    {'error': 'Tarea no encontrada'},
                    status=status.HTTP_404_NOT_FOUND
                )
        except Exception as e:
            return Response(
                {'error': f'Error al restaurar tarea: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def set_status(self, request, pk=None):
        """Actualizar rápidamente el estado de una tarea (para Kanban)."""
        task = self.get_object()
        new_status = request.data.get('status')
        allowed_statuses = {'todo', 'in_progress', 'review', 'done', 'cancelled'}
        if new_status not in allowed_statuses:
            return Response({'detail': 'Estado inválido'}, status=status.HTTP_400_BAD_REQUEST)

        task.status = new_status
        # Si se marca done, poner completed_at si no existe; si se saca de done, limpiar
        if new_status == 'done' and not getattr(task, 'completed_at', None):
            task.completed_at = timezone.now()
        elif new_status != 'done' and getattr(task, 'completed_at', None):
            task.completed_at = None
        task.save(update_fields=['status', 'completed_at', 'updated_at'])
        return Response(self.get_serializer(task).data)

    @action(detail=True, methods=['delete'])
    def permanent_delete(self, request, pk=None):
        """Eliminar permanentemente desde la papelera."""
        try:
            task = Task.objects.filter(
                id=pk,
                is_deleted=True
            ).filter(
                models.Q(created_by=request.user) | models.Q(assigned_to=request.user)
            ).first()
            if task:
                task.delete()  # Eliminación permanente
                return Response(status=status.HTTP_204_NO_CONTENT)
            else:
                return Response(
                    {'error': 'Tarea no encontrada'},
                    status=status.HTTP_404_NOT_FOUND
                )
        except Exception as e:
            return Response(
                {'error': f'Error al eliminar tarea: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['post'])
    def create_recurring(self, request):
        """Crea una tarea recurrente"""
        try:
            data = request.data.copy()

            # Validar patrón de recurrencia
            recurring_pattern = data.get('recurring_pattern', {})
            if not recurring_pattern.get('type'):
                return Response(
                    {'error': 'Se requiere especificar el tipo de recurrencia'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Crear la tarea recurrente
            data['is_recurring'] = True
            # No asignar created_by aquí, se hará en perform_create

            serializer = self.get_serializer(data=data)
            if serializer.is_valid():
                task = serializer.save(created_by=request.user)

                # NO crear la primera instancia recurrente aquí
                # Se creará solo cuando se complete esta tarea

                return Response(serializer.data, status=status.HTTP_201_CREATED)
            else:
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response(
                {'error': f'Error al crear tarea recurrente: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def complete_recurring(self, request, pk=None):
        """Completa una tarea recurrente y crea la siguiente instancia"""
        try:
            task = self.get_object()

            if not task.is_recurring:
                return Response(
                    {'error': 'Esta tarea no es recurrente'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Marcar como completada
            task.status = 'done'
            task.completed_at = timezone.now()
            task.save()

            # Crear la siguiente instancia
            RecurringTaskService.process_completed_recurring_task(task)

            return Response({'message': 'Tarea completada y próxima instancia creada'})

        except Exception as e:
            return Response(
                {'error': f'Error al completar tarea recurrente: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            ) 

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Marcar una tarea como completada (no recurrente)."""
        try:
            task = self.get_object()
            task.status = 'done'
            task.completed_at = timezone.now()
            task.save()
            serializer = self.get_serializer(task)
            return Response(serializer.data)
        except Exception as e:
            return Response(
                {'error': f'Error al completar tarea: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    # Comments
    @action(detail=True, methods=['get', 'post'])
    def comments(self, request, pk=None):
        task = self.get_object()
        if request.method == 'GET':
            serializer = TaskCommentSerializer(task.comments.order_by('-created_at'), many=True)
            return Response(serializer.data)
        # POST
        serializer = TaskCommentSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save(task=task, author=request.user)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['delete'], url_path='comments/(?P<comment_id>[^/.]+)')
    def delete_comment(self, request, pk=None, comment_id=None):
        """Eliminar un comentario concreto de la tarea"""
        try:
            task = self.get_object()
            comment = TaskComment.objects.filter(id=comment_id, task=task).first()
            if not comment:
                return Response({'detail': 'Comentario no encontrado'}, status=status.HTTP_404_NOT_FOUND)
            if comment.author != request.user and not request.user.is_staff:
                return Response({'detail': 'No autorizado'}, status=status.HTTP_403_FORBIDDEN)
            comment.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            return Response({'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # Attachments: listar y subir (multipart)
    @action(detail=True, methods=['get', 'post'], parser_classes=[MultiPartParser, FormParser])
    def attachments(self, request, pk=None):
        task = self.get_object()
        if request.method == 'GET':
            serializer = TaskAttachmentSerializer(task.attachments.order_by('-created_at'), many=True, context={'request': request})
            return Response(serializer.data)
        # POST (upload)
        upload = request.FILES.get('file')
        if not upload:
            return Response({'detail': 'Archivo requerido (field name: file)'}, status=status.HTTP_400_BAD_REQUEST)
        attachment = TaskAttachment.objects.create(
            task=task,
            uploaded_by=request.user,
            file=upload,
            filename=upload.name,
            file_size=upload.size,
            mime_type=getattr(upload, 'content_type', 'application/octet-stream') or 'application/octet-stream',
        )
        return Response(TaskAttachmentSerializer(attachment, context={'request': request}).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['delete'], url_path='attachments/(?P<attachment_id>[^/.]+)')
    def delete_attachment(self, request, pk=None, attachment_id=None):
        try:
            task = self.get_object()
            attachment = TaskAttachment.objects.filter(id=attachment_id, task=task).first()
            if not attachment:
                return Response({'detail': 'Adjunto no encontrado'}, status=status.HTTP_404_NOT_FOUND)
            if attachment.uploaded_by != request.user and not request.user.is_staff:
                return Response({'detail': 'No autorizado'}, status=status.HTTP_403_FORBIDDEN)
            attachment.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            return Response({'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)