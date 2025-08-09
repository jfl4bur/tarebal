"""
Módulo de sincronización para el CLI de Tarebal.
"""

import json
import requests
from datetime import datetime
from .config import Config


class SyncManager:
    """Gestor de sincronización para el CLI."""
    
    def __init__(self, config: Config):
        self.config = config
    
    def sync_projects(self):
        """Sincronizar proyectos."""
        try:
            response = requests.get(f"{self.config.server}/api/projects/",
                                    headers=self._auth_headers())
            if response.status_code == 200:
                return response.json()
            else:
                return None
        except Exception:
            return None
    
    def sync_tasks(self):
        """Sincronizar tareas."""
        try:
            response = requests.get(f"{self.config.server}/api/tasks/",
                                    headers=self._auth_headers())
            if response.status_code == 200:
                return response.json()
            else:
                return None
        except Exception:
            return None
    
    def sync_all(self):
        """Sincronizar todos los datos."""
        projects = self.sync_projects()
        tasks = self.sync_tasks()
        
        return {
            'projects': projects,
            'tasks': tasks,
            'synced_at': datetime.now().isoformat()
        } 

    def _auth_headers(self):
        # Soporta Basic o Bearer según credenciales guardadas
        creds = self.config.get_credentials()
        if not creds:
            return {}
        if 'password' in creds:
            import base64
            auth_string = f"{creds['username']}:{creds['password']}"
            auth_b64 = base64.b64encode(auth_string.encode('ascii')).decode('ascii')
            return {'Authorization': f'Basic {auth_b64}'}
        if 'access_token' in creds:
            return {'Authorization': f"Bearer {creds['access_token']}"}
        return {}