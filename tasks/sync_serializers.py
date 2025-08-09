"""
Serializers para el sistema de sincronización.
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model

from .sync_models import (
    SyncOperation,
    ClientSyncState,
    ObjectVersion,
    SyncBatch,
    SyncConflict,
)
from .models import Task
from projects.models import Project
from .serializers import TaskSerializer
from projects.serializers import ProjectSerializer


User = get_user_model()


class SyncOperationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SyncOperation
        fields = [
            'id', 'client_id', 'operation_type', 'model_name', 'object_id', 'data',
            'is_processed', 'processed_at', 'error_message', 'created_at'
        ]
        read_only_fields = ['id', 'is_processed', 'processed_at', 'error_message', 'created_at']


class ClientSyncStateSerializer(serializers.ModelSerializer):
    user = serializers.ReadOnlyField(source='user.email')

    class Meta:
        model = ClientSyncState
        fields = [
            'client_id', 'user', 'last_sync_at', 'last_operation_id',
            'client_version', 'client_type', 'is_online', 'last_seen_at'
        ]
        read_only_fields = ['last_sync_at', 'last_seen_at']


class ObjectVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ObjectVersion
        fields = ['model_name', 'object_id', 'version', 'data', 'created_at', 'updated_at']
        read_only_fields = ['version', 'created_at', 'updated_at']


class SyncBatchSerializer(serializers.ModelSerializer):
    user = serializers.ReadOnlyField(source='user.email')

    class Meta:
        model = SyncBatch
        fields = [
            'id', 'client_id', 'user', 'is_processed', 'processed_at',
            'operations_count', 'conflicts_count', 'errors_count', 'created_at'
        ]
        read_only_fields = ['id', 'is_processed', 'processed_at', 'created_at']


class SyncConflictSerializer(serializers.ModelSerializer):
    resolved_by = serializers.ReadOnlyField(source='resolved_by.email')

    class Meta:
        model = SyncConflict
        fields = [
            'id', 'model_name', 'object_id', 'server_data', 'client_data', 'resolved_data',
            'resolution', 'resolved_by', 'created_at', 'resolved_at'
        ]
        read_only_fields = ['id', 'created_at', 'resolved_at']


class SyncInitialResponseSerializer(serializers.Serializer):
    tasks = TaskSerializer(many=True)
    projects = ProjectSerializer(many=True)
    last_operation_id = serializers.UUIDField(required=False, allow_null=True)


class SyncChangesResponseSerializer(serializers.Serializer):
    tasks = TaskSerializer(many=True)
    projects = ProjectSerializer(many=True)
    since = serializers.UUIDField(required=False, allow_null=True)
    last_operation_id = serializers.UUIDField(required=False, allow_null=True)


class SyncProcessRequestSerializer(serializers.Serializer):
    client_id = serializers.UUIDField()
    operations = serializers.ListField(child=serializers.JSONField())


class SyncProcessResponseSerializer(serializers.Serializer):
    results = serializers.ListField(child=serializers.JSONField())
    errors = serializers.ListField(child=serializers.JSONField())
    updated_objects = serializers.DictField(child=serializers.JSONField())
    last_operation_id = serializers.UUIDField(required=False, allow_null=True)


