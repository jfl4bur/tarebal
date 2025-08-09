"""
Modelos para la gestión de proyectos.
"""

import uuid
from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _

User = get_user_model()


class Project(models.Model):
    """Modelo para proyectos."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='subprojects')
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_projects')
    collaborators = models.ManyToManyField(User, through='ProjectCollaboration', related_name='collaborated_projects')
    
    # Estado del proyecto
    STATUS_CHOICES = [
        ('active', 'Activo'),
        ('completed', 'Completado'),
        ('on_hold', 'En Pausa'),
        ('cancelled', 'Cancelado'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    # Configuración del proyecto
    is_public = models.BooleanField(default=False)
    is_archived = models.BooleanField(default=False)
    
    # Vista por defecto
    DEFAULT_VIEW_CHOICES = [
        ('kanban', 'Kanban'),
        ('list', 'Lista'),
        ('calendar', 'Calendario'),
        ('gantt', 'Gantt'),
    ]
    default_view = models.CharField(max_length=20, choices=DEFAULT_VIEW_CHOICES, default='kanban')
    
    # Configuración de Kanban
    kanban_columns = models.JSONField(default=list)
    labels = models.JSONField(default=list)
    
    # Fechas
    start_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    def __str__(self):
        return self.name
    
    @property
    def is_subproject(self):
        return self.parent is not None
    
    @property
    def has_subprojects(self):
        return self.subprojects.exists()


class ProjectCollaboration(models.Model):
    """Relación entre usuarios y proyectos con permisos."""
    PERMISSION_CHOICES = [
        ('owner', 'Propietario'),
        ('admin', 'Administrador'),
        ('editor', 'Editor'),
        ('viewer', 'Solo lectura'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    permission = models.CharField(max_length=20, choices=PERMISSION_CHOICES, default='viewer')
    joined_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'project']
    
    def __str__(self):
        return f"{self.user.email} - {self.project.name} ({self.permission})"


class ProjectTemplate(models.Model):
    """Plantillas de proyectos reutilizables."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_templates')
    is_public = models.BooleanField(default=False)
    
    # Configuración de la plantilla
    default_view = models.CharField(max_length=20, choices=Project.DEFAULT_VIEW_CHOICES, default='kanban')
    kanban_columns = models.JSONField(default=list)
    labels = models.JSONField(default=list)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.name


class ProjectActivity(models.Model):
    """Actividad y cambios en proyectos."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='activities')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='project_activities')
    
    ACTION_CHOICES = [
        ('created', 'Creado'),
        ('updated', 'Actualizado'),
        ('deleted', 'Eliminado'),
        ('member_added', 'Miembro agregado'),
        ('member_removed', 'Miembro removido'),
        ('archived', 'Archivado'),
        ('unarchived', 'Desarchivado'),
    ]
    
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    details = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.email} {self.get_action_display()} {self.project.name}"


class ProjectSettings(models.Model):
    """Configuraciones específicas del proyecto."""
    project = models.OneToOneField(Project, on_delete=models.CASCADE, related_name='settings')
    
    # Configuración de tareas
    auto_assign_creator = models.BooleanField(default=True)
    allow_self_assignment = models.BooleanField(default=True)
    require_due_date = models.BooleanField(default=False)
    
    # Configuración de notificaciones
    notify_on_task_create = models.BooleanField(default=True)
    notify_on_task_update = models.BooleanField(default=True)
    notify_on_task_complete = models.BooleanField(default=True)
    
    # Configuración de archivo
    auto_archive_completed = models.BooleanField(default=True)
    archive_after_days = models.PositiveIntegerField(default=30)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Settings for {self.project.name}" 