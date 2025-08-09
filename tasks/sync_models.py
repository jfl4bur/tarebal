"""
Modelos para el sistema de sincronización offline.
"""

import uuid
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class SyncOperation(models.Model):
    """
    Operaciones de sincronización para el protocolo híbrido.
    """
    OPERATION_TYPES = [
        ('create', 'Crear'),
        ('update', 'Actualizar'),
        ('delete', 'Eliminar'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client_id = models.UUIDField()  # ID del cliente que envió la operación
    operation_type = models.CharField(max_length=20, choices=OPERATION_TYPES)
    model_name = models.CharField(max_length=100)  # Nombre del modelo
    object_id = models.UUIDField()  # ID del objeto
    data = models.JSONField()  # Datos de la operación
    
    # Estado de la operación
    is_processed = models.BooleanField(default=False)
    processed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'tasks_sync_operation'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['client_id']),
            models.Index(fields=['is_processed']),
            models.Index(fields=['model_name', 'object_id']),
        ]
    
    def __str__(self):
        return f"{self.operation_type} {self.model_name}:{self.object_id}"


class ClientSyncState(models.Model):
    """
    Estado de sincronización de cada cliente.
    """
    client_id = models.UUIDField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sync_states')
    
    # Última sincronización
    last_sync_at = models.DateTimeField(auto_now=True)
    last_operation_id = models.UUIDField(null=True, blank=True)
    
    # Configuración del cliente
    client_version = models.CharField(max_length=50, blank=True)
    client_type = models.CharField(max_length=50, blank=True)  # 'web', 'cli', 'mobile'
    
    # Estado de conexión
    is_online = models.BooleanField(default=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tasks_client_sync_state'
    
    def __str__(self):
        return f"Cliente {self.client_id} - {self.user.email}"


class ObjectVersion(models.Model):
    """
    Control de versiones de objetos para sincronización.
    """
    model_name = models.CharField(max_length=100)
    object_id = models.UUIDField()
    version = models.PositiveIntegerField(default=1)
    
    # Datos del objeto
    data = models.JSONField()
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tasks_object_version'
        unique_together = ['model_name', 'object_id']
        indexes = [
            models.Index(fields=['model_name', 'object_id']),
            models.Index(fields=['version']),
        ]
    
    def __str__(self):
        return f"{self.model_name}:{self.object_id} v{self.version}"


class SyncConflict(models.Model):
    """
    Conflictos de sincronización resueltos.
    """
    RESOLUTION_CHOICES = [
        ('server_wins', 'Servidor gana'),
        ('client_wins', 'Cliente gana'),
        ('manual', 'Resolución manual'),
        ('merged', 'Fusionado'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    model_name = models.CharField(max_length=100)
    object_id = models.UUIDField()
    
    # Datos del conflicto
    server_data = models.JSONField()
    client_data = models.JSONField()
    resolved_data = models.JSONField()
    
    # Resolución
    resolution = models.CharField(max_length=20, choices=RESOLUTION_CHOICES)
    resolved_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='resolved_conflicts')
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'tasks_sync_conflict'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Conflicto en {self.model_name}:{self.object_id}"


class SyncBatch(models.Model):
    """
    Lotes de sincronización para optimizar el rendimiento.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client_id = models.UUIDField()
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sync_batches')
    
    # Estado del lote
    is_processed = models.BooleanField(default=False)
    processed_at = models.DateTimeField(null=True, blank=True)
    
    # Estadísticas
    operations_count = models.PositiveIntegerField(default=0)
    conflicts_count = models.PositiveIntegerField(default=0)
    errors_count = models.PositiveIntegerField(default=0)
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'tasks_sync_batch'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Lote {self.id} - {self.operations_count} operaciones"


class SyncLog(models.Model):
    """
    Log de sincronización para debugging y auditoría.
    """
    LOG_LEVELS = [
        ('debug', 'Debug'),
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('error', 'Error'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client_id = models.UUIDField()
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sync_logs')
    
    level = models.CharField(max_length=20, choices=LOG_LEVELS, default='info')
    message = models.TextField()
    
    # Datos adicionales
    metadata = models.JSONField(default=dict)
    
    # Campos de auditoría
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'tasks_sync_log'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['client_id']),
            models.Index(fields=['level']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.level}: {self.message[:50]}" 