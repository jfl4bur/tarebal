"""
Vistas para el protocolo de sincronización híbrido.
"""

from typing import Dict, Any, List, Tuple
from uuid import UUID

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import status, permissions, views
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes

from .models import Task
from projects.models import Project
from .sync_models import SyncOperation, ClientSyncState, ObjectVersion, SyncBatch, SyncConflict
from .sync_serializers import (
    SyncOperationSerializer,
    ClientSyncStateSerializer,
    ObjectVersionSerializer,
    SyncBatchSerializer,
    SyncConflictSerializer,
    SyncInitialResponseSerializer,
    SyncChangesResponseSerializer,
    SyncProcessRequestSerializer,
)
from .serializers import TaskSerializer
from projects.serializers import ProjectSerializer


MODEL_MAP = {
    'tasks.Task': Task,
    'projects.Project': Project,
}

SERIALIZER_MAP = {
    Task: TaskSerializer,
    Project: ProjectSerializer,
}


def _serialize_updated_objects(task_qs, project_qs):
    return {
        'tasks': TaskSerializer(task_qs, many=True).data,
        'projects': ProjectSerializer(project_qs, many=True).data,
    }


def _collect_versions(task_qs, project_qs):
    versions = []
    for t in task_qs:
        ov = ObjectVersion.objects.filter(model_name='tasks.Task', object_id=t.id).first()
        if ov:
            versions.append({'model_name': 'tasks.Task', 'object_id': str(t.id), 'version': ov.version})
    for p in project_qs:
        ov = ObjectVersion.objects.filter(model_name='projects.Project', object_id=p.id).first()
        if ov:
            versions.append({'model_name': 'projects.Project', 'object_id': str(p.id), 'version': ov.version})
    return versions


class SyncInitialView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Entrega un snapshot inicial para bootstrap del cliente."""
        tasks = Task.objects.filter(
            Q(created_by=request.user) | Q(assigned_to=request.user),
            is_deleted=False
        )
        projects = Project.objects.filter(owner=request.user, is_deleted=False)

        last_op = SyncOperation.objects.filter(client_id__isnull=False).order_by('-created_at').first()
        data = {
            'tasks': TaskSerializer(tasks, many=True).data,
            'projects': ProjectSerializer(projects, many=True).data,
            'versions': _collect_versions(tasks, projects),
            'last_operation_id': getattr(last_op, 'id', None)
        }
        return Response(data)


class SyncChangesView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        """Devuelve solo los objetos cambiados desde una operación dada (delta)."""
        since = request.query_params.get('since') or request.query_params.get('last_operation_id')

        baseline_dt = None
        if since:
            try:
                op = SyncOperation.objects.filter(id=since).first()
                if op:
                    baseline_dt = op.created_at
            except Exception:
                baseline_dt = None

        task_q = Task.objects.filter(Q(created_by=request.user) | Q(assigned_to=request.user))
        project_q = Project.objects.filter(owner=request.user)

        if baseline_dt:
            task_q = task_q.filter(Q(updated_at__gte=baseline_dt) | Q(deleted_at__gte=baseline_dt))
            project_q = project_q.filter(Q(updated_at__gte=baseline_dt) | Q(deleted_at__gte=baseline_dt))

        last_op = SyncOperation.objects.order_by('-created_at').first()
        data = {
            'tasks': TaskSerializer(task_q, many=True).data,
            'projects': ProjectSerializer(project_q, many=True).data,
            'versions': _collect_versions(task_q, project_q),
            'since': since,
            'last_operation_id': getattr(last_op, 'id', None)
        }
        return Response(data)


class SyncProcessView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        """
        Recibe un lote de operaciones del cliente y las procesa de forma serializada.
        Cada operación: {operation_type, model_name, object_id, data}
        """
        serializer = SyncProcessRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        client_id = serializer.validated_data['client_id']
        operations: List[Dict[str, Any]] = serializer.validated_data['operations']

        batch = SyncBatch.objects.create(
            client_id=client_id,
            user=request.user,
            operations_count=len(operations),
        )

        results: List[Dict[str, Any]] = []
        errors: List[Dict[str, Any]] = []
        # Mapa de IDs temporales del cliente -> IDs reales del servidor para este batch
        temp_id_map: Dict[str, str] = {}

        with transaction.atomic():
            for op in operations:
                try:
                    result = self._process_operation(request, client_id, op, temp_id_map)
                    results.append({
                        'client_object_id': op.get('object_id'),
                        'model_name': op.get('model_name'),
                        'operation_type': op.get('operation_type'),
                        'status': 'ok',
                        'detail': result,
                    })
                    # Si fue un create, registrar mapping para siguientes operaciones del batch
                    if op.get('operation_type') == 'create' and result and result.get('server_id'):
                        coid = op.get('object_id')
                        if coid:
                            temp_id_map[str(coid)] = str(result['server_id'])
                except Exception as e:
                    errors.append({
                        'client_object_id': op.get('object_id'),
                        'model_name': op.get('model_name'),
                        'operation_type': op.get('operation_type'),
                        'error': str(e),
                    })

            batch.is_processed = True
            batch.processed_at = timezone.now()
            batch.conflicts_count = SyncConflict.objects.filter(created_at__gte=batch.created_at).count()
            batch.errors_count = len(errors)
            batch.save()

            # Estado actualizado para el cliente
            ClientSyncState.objects.update_or_create(
                client_id=client_id,
                defaults={
                    'user': request.user,
                    'client_type': 'cli',
                    'is_online': True,
                    'last_seen_at': timezone.now(),
                }
            )

        # Devolver objetos actualizados del usuario
        updated_tasks = Task.objects.filter(Q(created_by=request.user) | Q(assigned_to=request.user))
        updated_projects = Project.objects.filter(owner=request.user)
        last_op = SyncOperation.objects.order_by('-created_at').first()

        response = {
            'results': results,
            'errors': errors,
            'updated_objects': _serialize_updated_objects(updated_tasks, updated_projects),
            'last_operation_id': getattr(last_op, 'id', None),
        }

        return Response(response, status=status.HTTP_200_OK)

    def _process_operation(self, request, client_id: UUID, op: Dict[str, Any], temp_id_map: Dict[str, str]) -> Dict[str, Any]:
        # Limpiar datos para registro (evitar objetos no serializables)
        def to_jsonable(value):
            from uuid import UUID as _UUID
            from datetime import datetime as _DT
            from django.db.models import Model as _Model
            if isinstance(value, _UUID):
                return str(value)
            if isinstance(value, _DT):
                return value.isoformat()
            if isinstance(value, _Model):
                pk = getattr(value, 'pk', None)
                return str(pk) if pk is not None else None
            if isinstance(value, dict):
                return {k: to_jsonable(v) for k, v in value.items()}
            if isinstance(value, (list, tuple, set)):
                return [to_jsonable(v) for v in value]
            return value

        raw_data = op.get('data', {})
        safe_data = to_jsonable(raw_data)

        operation = SyncOperation.objects.create(
            client_id=client_id,
            operation_type=op['operation_type'],
            model_name=op['model_name'],
            object_id=op['object_id'],
            data=safe_data,
        )

        model_name = op['model_name']
        Model = MODEL_MAP.get(model_name)
        if not Model:
            raise ValueError(f"Modelo no soportado: {model_name}")

        data = dict(op.get('data', {}))
        object_id = op['object_id']

        # Permisos simples por ahora
        if Model is Task:
            perm_q = Q(created_by=request.user) | Q(assigned_to=request.user)
        elif Model is Project:
            perm_q = Q(owner=request.user)
        else:
            perm_q = Q()

        if op['operation_type'] == 'create':
            # Resolver posibles referencias por ID temporal en el mismo batch
            if Model is Task:
                proj_val = data.get('project')
                if isinstance(proj_val, str) and proj_val in temp_id_map:
                    data['project'] = temp_id_map[proj_val]
                elif isinstance(proj_val, str):
                    # Intento adicional: resolver por nombre para el owner
                    try:
                        p = Project.objects.filter(owner=request.user, name=proj_val).first()
                        if p:
                            data['project'] = str(p.id)
                    except Exception:
                        pass
                # Si viene como ID, asignar vía project_id para evitar necesidad de instancia
                proj_val = data.get('project')
                if proj_val and not isinstance(proj_val, Project):
                    data['project_id'] = proj_val
                    data.pop('project', None)
            if Model is Task:
                # No introducir objetos no serializables en data
                data.pop('created_by', None)
                instance = Model.objects.create(created_by=request.user, **data)
            elif Model is Project:
                data.pop('owner', None)
                instance = Model.objects.create(owner=request.user, **data)
            else:
                instance = Model.objects.create(**data)
        elif op['operation_type'] == 'update':
            instance = Model.objects.filter(Q(id=object_id) & perm_q).first()
            if not instance:
                raise ValueError('Objeto no encontrado o sin permisos')
            # Detección de conflictos por versión
            base_version = op.get('base_version') or data.pop('_base_version', None)
            current_version_obj = ObjectVersion.objects.filter(model_name=op['model_name'], object_id=instance.id).first()
            current_version = current_version_obj.version if current_version_obj else 0
            if base_version is not None and current_version and int(base_version) < int(current_version):
                # Conflicto: decidir resolución
                resolution = op.get('resolution', 'server_wins')
                SerializerCls = SERIALIZER_MAP.get(Model)
                server_data = SerializerCls(instance).data if SerializerCls else {}
                client_data = data
                resolved_data = server_data
                if resolution == 'client_wins':
                    # Aplicar cambios del cliente sobre el objeto
                    for k, v in client_data.items():
                        setattr(instance, k, v)
                    instance.save()
                    SerializerCls = SERIALIZER_MAP.get(Model)
                    resolved_data = SerializerCls(instance).data if SerializerCls else {}
                elif resolution == 'merged':
                    # Merge superficial: server_data como base, sobrescribir con client_data
                    merged = dict(server_data)
                    merged.update(client_data)
                    for k, v in client_data.items():
                        setattr(instance, k, v)
                    instance.save()
                    resolved_data = merged
                # Registrar conflicto
                SyncConflict.objects.create(
                    model_name=op['model_name'],
                    object_id=instance.id,
                    server_data=server_data,
                    client_data=client_data,
                    resolved_data=resolved_data,
                    resolution=resolution,
                    resolved_by=request.user,
                )
            else:
                # Sin conflicto: aplicar actualización
                # Normalizar FK project si viene por ID
                if Model is Task and 'project' in data and not isinstance(data.get('project'), Project):
                    data['project_id'] = data.pop('project')
                for k, v in data.items():
                    setattr(instance, k, v)
                instance.save()
        elif op['operation_type'] == 'delete':
            instance = Model.objects.filter(Q(id=object_id) & perm_q).first()
            if not instance:
                raise ValueError('Objeto no encontrado o sin permisos')
            # Soft delete si aplica
            if hasattr(instance, 'is_deleted'):
                instance.is_deleted = True
                if hasattr(instance, 'deleted_at'):
                    instance.deleted_at = timezone.now()
                instance.save()
            else:
                instance.delete()
        else:
            raise ValueError('operation_type inválido')

        # Versionado simple
        # Versionado: incrementar solo si hubo cambio (create/update no-conflict o client_wins/merged)
        should_increment = True
        if op['operation_type'] == 'update':
            base_version = op.get('base_version') or op.get('data', {}).get('_base_version')
            current_version_obj = ObjectVersion.objects.filter(model_name=op['model_name'], object_id=instance.id).first()
            current_version = current_version_obj.version if current_version_obj else 0
            if base_version is not None and current_version and int(base_version) < int(current_version):
                # server_wins no incrementa
                if op.get('resolution', 'server_wins') == 'server_wins':
                    should_increment = False
        if should_increment:
            existing = ObjectVersion.objects.filter(model_name=op['model_name'], object_id=instance.id).first()
            next_version = (existing.version + 1) if existing else 1
            ObjectVersion.objects.update_or_create(
                model_name=op['model_name'],
                object_id=instance.id,
                defaults={
                    'data': {},
                    'version': next_version,
                }
            )

        operation.is_processed = True
        operation.processed_at = timezone.now()
        operation.save()

        latest_version = ObjectVersion.objects.filter(model_name=op['model_name'], object_id=instance.id).first()
        return {
            'server_id': str(instance.id),
            'version': latest_version.version if latest_version else 1,
        }


class SyncStateView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        client_id = request.query_params.get('client_id')
        if not client_id:
            return Response({'detail': 'client_id requerido'}, status=status.HTTP_400_BAD_REQUEST)
        state, _ = ClientSyncState.objects.get_or_create(client_id=client_id, defaults={'user': request.user})
        return Response(ClientSyncStateSerializer(state).data)


