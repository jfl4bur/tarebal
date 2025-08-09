"""
Serializers para la aplicación de proyectos.
"""

from rest_framework import serializers
from .models import Project, ProjectCollaboration


class ProjectSerializer(serializers.ModelSerializer):
    """
    Serializer para el modelo Project.
    """
    owner = serializers.ReadOnlyField(source='owner.email')
    
    class Meta:
        model = Project
        fields = [
            'id', 'name', 'description', 'parent', 'owner', 'status',
            'is_public', 'is_archived', 'default_view',
            'kanban_columns', 'labels', 'start_date', 'due_date',
            'created_at', 'updated_at', 'is_deleted', 'deleted_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'is_deleted', 'deleted_at'] 


class ProjectCollaborationSerializer(serializers.ModelSerializer):
    user_email = serializers.ReadOnlyField(source='user.email')

    class Meta:
        model = ProjectCollaboration
        fields = ['user', 'user_email', 'project', 'permission', 'joined_at']
        read_only_fields = ['joined_at', 'project']