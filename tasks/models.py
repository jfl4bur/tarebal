"""
Modelos para la gestión de tareas.
"""

import uuid
from django.db import models
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


class Task(models.Model):
    """
    Modelo principal para tareas.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=500)
    description = models.TextField(blank=True)
    
    # Relaciones
    project = models.ForeignKey('projects.Project', on_delete=models.CASCADE, related_name='tasks')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='subtasks')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tasks')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_tasks')
    
    # Estado y prioridad
    STATUS_CHOICES = [
        ('todo', 'Por hacer'),
        ('in_progress', 'En progreso'),
        ('review', 'En revisión'),
        ('done', 'Hecho'),
        ('cancelled', 'Cancelado'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='todo')
    
    PRIORITY_CHOICES = [
        ('low', 'Baja'),
        ('medium', 'Media'),
        ('high', 'Alta'),
        ('urgent', 'Urgente'),
    ]
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    
    # Fechas
    due_date = models.DateTimeField(null=True, blank=True)
    start_date = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Configuración
    is_recurring = models.BooleanField(default=False, verbose_name="Es recurrente")
    recurring_pattern = models.JSONField(
        default=dict, 
        blank=True, 
        null=True,
        verbose_name="Patrón de recurrencia",
        help_text="Configuración de recurrencia (diaria, semanal, mensual, etc.)"
    )
    next_due_date = models.DateTimeField(
        null=True, 
        blank=True,
        verbose_name="Próxima fecha de vencimiento",
        help_text="Fecha automática calculada para la próxima ocurrencia"
    )
    parent_recurring_task = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='recurring_instances',
        verbose_name="Tarea recurrente padre",
        help_text="Tarea original que genera las instancias recurrentes"
    )
    estimated_hours = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Etiquetas y metadatos
    tags = models.JSONField(null=True, blank=True)  # ['bug', 'frontend', 'urgent']
    labels = models.JSONField(null=True, blank=True)  # [{'name': 'Bug', 'color': '#ff0000'}]
    
    # Dependencias
    dependencies = models.ManyToManyField('self', symmetrical=False, blank=True, related_name='dependent_tasks')
    
    # Metadatos
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'tasks_task'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['priority']),
            models.Index(fields=['due_date']),
            models.Index(fields=['assigned_to']),
            models.Index(fields=['project']),
        ]
    
    def __str__(self):
        return self.title
    
    @property
    def is_overdue(self):
        if self.due_date and self.status not in ['done', 'cancelled']:
            return timezone.now() > self.due_date
        return False
    
    @property
    def is_subtask(self):
        return self.parent is not None
    
    @property
    def has_subtasks(self):
        return self.subtasks.exists()
    
    @property
    def progress_percentage(self):
        if self.status == 'done':
            return 100
        elif self.status == 'cancelled':
            return 0
        elif self.status == 'in_progress':
            return 50
        elif self.status == 'review':
            return 75
        else:
            return 0
    
    def save(self, *args, **kwargs):
        # Establecer valores por defecto para campos JSON
        if self.recurring_pattern is None:
            self.recurring_pattern = {}
        if self.tags is None:
            self.tags = []
        if self.labels is None:
            self.labels = []
        super().save(*args, **kwargs)
    
    def mark_as_completed(self):
        """Marcar tarea como completada."""
        self.status = 'done'
        self.completed_at = timezone.now()
        self.save()
    
    def create_recurring_task(self):
        """Crear la siguiente tarea recurrente."""
        if not self.is_recurring or not self.recurring_pattern:
            return None
        
        pattern = self.recurring_pattern
        task_type = pattern.get('type', 'daily')
        interval = pattern.get('interval', 1)
        
        # Calcular la siguiente fecha
        if task_type == 'daily':
            next_date = self.due_date + timedelta(days=interval)
        elif task_type == 'weekly':
            next_date = self.due_date + timedelta(weeks=interval)
        elif task_type == 'monthly':
            # Lógica simplificada para mensual
            next_date = self.due_date + timedelta(days=30 * interval)
        else:
            return None
        
        # Crear nueva tarea
        new_task = Task.objects.create(
            title=self.title,
            description=self.description,
            project=self.project,
            assigned_to=self.assigned_to,
            created_by=self.created_by,
            priority=self.priority,
            due_date=next_date,
            is_recurring=self.is_recurring,
            recurring_pattern=self.recurring_pattern,
            estimated_hours=self.estimated_hours,
            tags=self.tags,
            labels=self.labels
        )
        
        return new_task


class TaskComment(models.Model):
    """
    Comentarios en tareas.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='task_comments')
    content = models.TextField()
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tasks_task_comment'
        ordering = ['created_at']
    
    def __str__(self):
        return f"Comentario en {self.task.title} por {self.author.email}"


class TaskAttachment(models.Model):
    """
    Adjuntos de tareas.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='attachments')
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='task_attachments')
    
    file = models.FileField(upload_to='task_attachments/')
    filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField()
    mime_type = models.CharField(max_length=100)
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'tasks_task_attachment'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.filename} en {self.task.title}"


class TaskTimeEntry(models.Model):
    """
    Registro de tiempo dedicado a tareas.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='time_entries')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='task_time_entries')
    
    start_time = models.DateTimeField()
    end_time = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(null=True, blank=True)
    description = models.TextField(blank=True)
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tasks_task_time_entry'
        ordering = ['-start_time']
    
    def __str__(self):
        return f"Tiempo en {self.task.title} por {self.user.email}"
    
    def save(self, *args, **kwargs):
        # Calcular duración automáticamente
        if self.start_time and self.end_time:
            duration = self.end_time - self.start_time
            self.duration_minutes = int(duration.total_seconds() / 60)
        super().save(*args, **kwargs)


class TaskActivity(models.Model):
    """
    Actividad y cambios en tareas.
    """
    ACTION_CHOICES = [
        ('created', 'Creada'),
        ('updated', 'Actualizada'),
        ('deleted', 'Eliminada'),
        ('status_changed', 'Estado cambiado'),
        ('assigned', 'Asignada'),
        ('unassigned', 'Desasignada'),
        ('commented', 'Comentada'),
        ('attachment_added', 'Adjunto añadido'),
        ('time_logged', 'Tiempo registrado'),
    ]
    
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='activities')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='task_activities')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    description = models.TextField()
    
    # Datos adicionales de la actividad
    metadata = models.JSONField(default=dict)
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'tasks_task_activity'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.task.title} - {self.get_action_display()} por {self.user.email}"


class TaskReminder(models.Model):
    """
    Recordatorios de tareas.
    """
    REMINDER_TYPE_CHOICES = [
        ('email', 'Email'),
        ('push', 'Push'),
        ('sms', 'SMS'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='reminders')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='task_reminders')
    
    reminder_type = models.CharField(max_length=20, choices=REMINDER_TYPE_CHOICES, default='email')
    reminder_time = models.DateTimeField()
    message = models.TextField(blank=True)
    
    # Estado del recordatorio
    is_sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'tasks_task_reminder'
        ordering = ['reminder_time']
    
    def __str__(self):
        return f"Recordatorio para {self.task.title} - {self.user.email}"


class TaskDependency(models.Model):
    """
    Dependencias entre tareas.
    """
    DEPENDENCY_TYPE_CHOICES = [
        ('blocks', 'Bloquea'),
        ('requires', 'Requiere'),
        ('related', 'Relacionada'),
    ]
    
    from_task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='dependencies_from')
    to_task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='dependencies_to')
    dependency_type = models.CharField(max_length=20, choices=DEPENDENCY_TYPE_CHOICES, default='blocks')
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'tasks_task_dependency'
        unique_together = ['from_task', 'to_task']
    
    def __str__(self):
        return f"{self.from_task.title} {self.get_dependency_type_display()} {self.to_task.title}"


class TaskTemplate(models.Model):
    """
    Plantillas para tareas.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    # Configuración de la tarea
    title_template = models.CharField(max_length=500)
    description_template = models.TextField(blank=True)
    estimated_hours = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    priority = models.CharField(max_length=20, choices=Task.PRIORITY_CHOICES, default='medium')
    
    # Configuración de la plantilla
    is_public = models.BooleanField(default=False)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_task_templates')
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tasks_task_template'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.name 