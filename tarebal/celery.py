"""
Configuración de Celery para Tarebal.
"""

import os
from celery import Celery

# Establecer la variable de entorno por defecto para Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tarebal.settings')

app = Celery('tarebal')

# Usar la configuración de Django para Celery
app.config_from_object('django.conf:settings', namespace='CELERY')

# Cargar tareas automáticamente desde todos los archivos tasks.py registrados
app.autodiscover_tasks()

@app.task(bind=True)
def debug_task(self):
    print(f'Request: {self.request!r}') 