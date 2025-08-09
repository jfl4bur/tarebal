"""
Vistas API auxiliares de nivel raíz (no pertenecen a un app específico).
"""

from django.db.models import Q
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from tasks.models import Task
from tasks.serializers import TaskSerializer
from projects.models import Project
from projects.serializers import ProjectSerializer


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def trash_aggregated(request):
    """Devuelve tareas y proyectos eliminados (papelera) en una sola respuesta."""
    tasks_qs = Task.objects.filter(
        Q(created_by=request.user) | Q(assigned_to=request.user),
        is_deleted=True,
    ).select_related('project', 'assigned_to', 'created_by')

    projects_qs = Project.objects.filter(
        owner=request.user,
        is_deleted=True,
    ).select_related('parent')

    tasks_data = TaskSerializer(tasks_qs, many=True).data
    projects_data = ProjectSerializer(projects_qs, many=True).data

    return Response({
        'tasks': tasks_data,
        'projects': projects_data,
    })


