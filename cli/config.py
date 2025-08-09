"""
Configuración del cliente CLI.
"""

import os
import json
from pathlib import Path
from datetime import datetime, timedelta


class Config:
    """Gestor de configuración del cliente CLI."""
    
    def __init__(self):
        self.config_dir = Path.home() / '.tarebal'
        self.config_file = self.config_dir / 'config.json'
        self.credentials_file = self.config_dir / 'credentials.json'
        
        # Crear directorio si no existe
        self.config_dir.mkdir(exist_ok=True)
    
    def is_configured(self):
        """Verificar si el cliente está configurado."""
        return self.credentials_file.exists()
    
    def get_credentials(self):
        """Obtener credenciales guardadas."""
        if not self.credentials_file.exists():
            return None
        
        try:
            with open(self.credentials_file, 'r') as f:
                data = json.load(f)
                return data
        except Exception:
            return None
    
    def set_credentials(self, server, username, access_token, refresh_token):
        """Guardar credenciales y mantener/crear client_id persistente."""
        import uuid
        existing = self.get_credentials() or {}
        client_id = existing.get('client_id') or str(uuid.uuid4())
        data = {
            'server': server.rstrip('/'),
            'username': username,
            'access_token': access_token,
            'refresh_token': refresh_token,
            'client_id': client_id,
            'created_at': datetime.now().isoformat()
        }
        with open(self.credentials_file, 'w') as f:
            json.dump(data, f, indent=2)
    
    def clear_credentials(self):
        """Eliminar credenciales."""
        if self.credentials_file.exists():
            self.credentials_file.unlink()
    
    @property
    def server(self):
        """Obtener URL del servidor."""
        creds = self.get_credentials()
        return creds['server'] if creds else "http://localhost:7000"
    
    @property
    def username(self):
        """Obtener nombre de usuario."""
        creds = self.get_credentials()
        return creds['username'] if creds else None
    
    @property
    def access_token(self):
        """Obtener token de acceso."""
        creds = self.get_credentials()
        return creds['access_token'] if creds else None
    
    @property
    def refresh_token(self):
        """Obtener token de refresco."""
        creds = self.get_credentials()
        return creds['refresh_token'] if creds else None
    
    @property
    def client_id(self):
        """Identificador único del cliente para sincronización."""
        creds = self.get_credentials()
        return creds.get('client_id') if creds else None
    
    def refresh_access_token(self):
        """Refrescar token de acceso."""
        import requests
        
        creds = self.get_credentials()
        if not creds:
            return False
        
        try:
            response = requests.post(f"{creds['server']}/api/token/refresh/", 
                                   json={'refresh': creds['refresh_token']})
            
            if response.status_code == 200:
                tokens = response.json()
                new_access = tokens.get('access')
                new_refresh = tokens.get('refresh', creds.get('refresh_token'))
                if not new_access:
                    return False
                self.set_credentials(
                    creds['server'],
                    creds['username'],
                    new_access,
                    new_refresh
                )
                return True
            else:
                return False
                
        except Exception:
            return False 