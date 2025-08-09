"""
Serializers para la aplicación de tareas.
"""

from rest_framework import serializers
from .models import Task, TaskComment, TaskAttachment


class TaskSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo Task.
    """
    created_by = serializers.ReadOnlyField(source='created_by.email')
    project_name = serializers.ReadOnlyField(source='project.name')
    
    # Recurring task fields
    is_recurring = serializers.BooleanField(required=False, default=False)
    recurring_pattern = serializers.JSONField(required=False, allow_null=True)
    next_due_date = serializers.DateTimeField(read_only=True)
    parent_recurring_task = serializers.PrimaryKeyRelatedField(
        read_only=True, 
        source='parent_recurring_task.id'
    )
    recurring_summary = serializers.SerializerMethodField()
    comments_count = serializers.SerializerMethodField()
    attachments_count = serializers.SerializerMethodField()
    
    def get_recurring_summary(self, obj):
        """Obtiene el resumen de recurrencia de la tarea"""
        from .services import RecurringTaskService
        return RecurringTaskService.get_recurring_summary(obj)
    
    def get_comments_count(self, obj):
        try:
            return obj.comments.count()
        except Exception:
            return 0
    
    def get_attachments_count(self, obj):
        try:
            return obj.attachments.count()
        except Exception:
            return 0
    
    class Meta:
        model = Task
        fields = [
            'id', 'title', 'description', 'project', 'project_name', 'parent',
            'created_by', 'status', 'priority', 'due_date', 'start_date',
            'completed_at', 'is_recurring', 'recurring_pattern', 'next_due_date',
            'parent_recurring_task', 'recurring_summary', 'comments_count', 'attachments_count',
            'estimated_hours', 'tags', 'labels',
            'created_at', 'updated_at', 'is_deleted', 'deleted_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'is_deleted', 'deleted_at'] 


class TaskCommentSerializer(serializers.ModelSerializer):
    author = serializers.ReadOnlyField(source='author.email')
    
    class Meta:
        model = TaskComment
        fields = ['id', 'task', 'author', 'content', 'created_at']
        read_only_fields = ['id', 'task', 'author', 'created_at']


class TaskAttachmentSerializer(serializers.ModelSerializer):
    uploaded_by = serializers.ReadOnlyField(source='uploaded_by.email')
    
    class Meta:
        model = TaskAttachment
        fields = ['id', 'task', 'uploaded_by', 'filename', 'file_size', 'mime_type', 'file', 'created_at']
        read_only_fields = ['id', 'task', 'uploaded_by', 'created_at']


class TaskStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=['todo', 'in_progress', 'review', 'done', 'cancelled'])