"""
Módulo de almacenamiento local para el CLI de Tarebal.
"""

import json
import os
from pathlib import Path
from datetime import datetime


class LocalStorage:
    """Gestor de almacenamiento local para el CLI."""
    
    def __init__(self, data_dir: str = None):
        if data_dir is None:
            data_dir = Path.home() / '.tarebal' / 'data'
        
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.queue_file = self.data_dir / 'operations_queue.json'
        self.versions_file = self.data_dir / 'versions.json'
    
    def save_projects(self, projects):
        """Guardar proyectos localmente."""
        file_path = self.data_dir / 'projects.json'
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(projects, f, indent=2, default=str)
    
    def load_projects(self):
        """Cargar proyectos desde almacenamiento local."""
        file_path = self.data_dir / 'projects.json'
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def save_tasks(self, tasks):
        """Guardar tareas localmente."""
        file_path = self.data_dir / 'tasks.json'
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(tasks, f, indent=2, default=str)
    
    def load_tasks(self):
        """Cargar tareas desde almacenamiento local."""
        file_path = self.data_dir / 'tasks.json'
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def save_sync_info(self, sync_data):
        """Guardar información de sincronización."""
        file_path = self.data_dir / 'sync_info.json'
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(sync_data, f, indent=2, default=str)
    
    def load_sync_info(self):
        """Cargar información de sincronización."""
        file_path = self.data_dir / 'sync_info.json'
        if file_path.exists():
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def clear_all(self):
        """Limpiar todos los datos locales."""
        for file_path in self.data_dir.glob('*.json'):
            file_path.unlink() 

    # --- Cola de operaciones locales ---
    def enqueue_operation(self, operation: dict):
        """Añadir una operación local a la cola."""
        ops = self.load_operations_queue()
        ops.append(operation)
        with open(self.queue_file, 'w', encoding='utf-8') as f:
            json.dump(ops, f, indent=2, default=str)

    def load_operations_queue(self):
        """Cargar la cola de operaciones locales."""
        if self.queue_file.exists():
            with open(self.queue_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []

    def clear_operations_queue(self):
        """Vaciar la cola de operaciones locales."""
        if self.queue_file.exists():
            with open(self.queue_file, 'w', encoding='utf-8') as f:
                json.dump([], f)

    # --- Mapping de IDs temporales -> reales ---
    def save_id_mapping(self, mapping: dict):
        path = self.data_dir / 'id_mapping.json'
        existing = {}
        if path.exists():
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    existing = json.load(f)
            except Exception:
                existing = {}
        existing.update(mapping)
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(existing, f, indent=2)

    def load_id_mapping(self) -> dict:
        path = self.data_dir / 'id_mapping.json'
        if path.exists():
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

    # --- Versionado local ---
    def _read_versions(self) -> dict:
        if self.versions_file.exists():
            try:
                with open(self.versions_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _write_versions(self, versions_map: dict):
        with open(self.versions_file, 'w', encoding='utf-8') as f:
            json.dump(versions_map, f, indent=2)

    def upsert_versions_from_list(self, versions: list):
        """Actualizar/insertar versiones desde una lista [{model_name, object_id, version}]."""
        vmap = self._read_versions()
        for item in versions or []:
            key = f"{item.get('model_name')}|{item.get('object_id')}"
            vmap[key] = int(item.get('version') or 0)
        self._write_versions(vmap)

    def get_version(self, model_name: str, object_id: str) -> int | None:
        vmap = self._read_versions()
        key = f"{model_name}|{object_id}"
        return vmap.get(key)

    # --- Utilidades de reescritura de IDs temporales ---
    def rewrite_operation_ids(self, operation: dict) -> dict:
        """Reescribir IDs temporales en la operación según el mapping persistido."""
        mapping = self.load_id_mapping()
        op = json.loads(json.dumps(operation))  # copia profunda
        model_name = op.get('model_name')
        data = op.get('data') or {}
        # Regla mínima: tasks.Task -> campo foreign key 'project'
        if model_name == 'tasks.Task' and 'project' in data:
            pid = str(data.get('project'))
            # 1) Si es UUID temporal mapeado
            if pid in mapping:
                data['project'] = mapping[pid]
            else:
                # 2) Si es un nombre, intentar resolver con projects.json
                try:
                    from uuid import UUID
                    # Si ya es UUID válido, no hacemos nada
                    UUID(pid)
                except Exception:
                    # No es UUID: intentar por nombre exacto
                    try:
                        projects = self.load_projects()
                        matches = [p for p in projects if str(p.get('name')) == pid]
                        if len(matches) == 1:
                            resolved = matches[0].get('id')
                            if resolved:
                                data['project'] = resolved
                    except Exception:
                        pass
        op['data'] = data
        return op