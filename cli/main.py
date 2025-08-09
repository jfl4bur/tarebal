"""
Cliente CLI para Tarebal.
"""

import click
import os

# Evitar UnicodeEncodeError en Windows con emojis/símbolos
_orig_click_echo = click.echo
def _safe_echo(message: str = "", **kwargs):
    try:
        _orig_click_echo(message, **kwargs)
    except UnicodeEncodeError:
        try:
            _orig_click_echo(message.encode('ascii', 'ignore').decode(), **kwargs)
        except Exception:
            _orig_click_echo(str(message), **kwargs)
click.echo = _safe_echo
import requests
import json
from datetime import datetime
from pathlib import Path
from .config import Config
from .sync import SyncManager
from .storage import LocalStorage


@click.group()
def cli():
    """Cliente CLI para Tarebal - Gestión de tareas y proyectos."""
    pass


@cli.command()
@click.option('--server', default='http://127.0.0.1:7000', help='URL del servidor (p.ej. http://127.0.0.1:7000)')
@click.option('--email', prompt='Email', help='Email del usuario')
@click.option('--password', prompt='Contraseña', hide_input=True, help='Contraseña')
def login(server, email, password):
    """Iniciar sesión (JWT) y guardar tokens localmente."""
    config = Config()
    
    try:
        resp = requests.post(f"{server.rstrip('/')}/api/token/", json={'email': email, 'password': password})
        if resp.status_code == 200:
            tokens = resp.json()
            config.set_credentials(server.rstrip('/'), email, tokens['access'], tokens['refresh'])
            click.echo("✅ Sesión iniciada correctamente (JWT)")
            click.echo(f"Servidor: {server}")
            click.echo(f"Usuario: {email}")
        else:
            click.echo("❌ Error de autenticación")
            click.echo(f"Código: {resp.status_code}")
            click.echo(f"Respuesta: {resp.text}")
            
    except Exception as e:
        click.echo(f"❌ Error de conexión: {e}")


@cli.command()
def logout():
    """Cerrar sesión."""
    config = Config()
    config.clear_credentials()
    click.echo("✅ Sesión cerrada")


@cli.command()
def status():
    """Mostrar estado de la sesión."""
    config = Config()
    
    if config.is_configured():
        creds = config.get_credentials()
        click.echo("✅ Sesión activa")
        click.echo(f"Servidor: {creds['server']}")
        click.echo(f"Usuario: {creds['username']}")
    else:
        click.echo("⚠ No hay sesión activa")


def get_auth_headers():
    """Obtener headers de autenticación."""
    config = Config()
    if not config.is_configured():
        return None
    
    creds = config.get_credentials()
    if not creds:
        return {}
    if creds.get('access_token'):
        return {'Authorization': f"Bearer {creds['access_token']}"}
    return {}

@cli.command()
def sync():
    """Sincronizar datos (pull/push) usando API de Sync."""
    config = Config()
    if not config.is_configured():
        click.echo("⚠ No hay sesión activa. Ejecuta: python -m cli.main login")
        return

    # Intentar refrescar token si fuera necesario
    if not config.access_token and config.refresh_token:
        ok = config.refresh_access_token()
        if not ok:
            click.echo("❌ No se pudo refrescar el token. Inicia sesión de nuevo.")
            return

    storage = LocalStorage()
    creds = config.get_credentials()
    headers = {'Authorization': f"Bearer {creds['access_token']}", 'Accept': 'application/json'}

    try:
        # Pull
        sync_info = storage.load_sync_info() or {}
        since = sync_info.get('last_operation_id')
        params = {'since': since} if since else {}
        r = requests.get(f"{config.server}/api/sync/changes/", headers=headers, params=params)
        if r.status_code == 401 and config.refresh_token:
            if config.refresh_access_token():
                headers = {'Authorization': f"Bearer {config.access_token}", 'Accept': 'application/json'}
                r = requests.get(f"{config.server}/api/sync/changes/", headers=headers, params=params)
        if r.status_code == 200:
            data = r.json()
            storage.save_projects(data.get('projects', []))
            storage.save_tasks(data.get('tasks', []))
            # Persistir versiones recibidas
            if data.get('versions'):
                storage.upsert_versions_from_list(data['versions'])
            if data.get('last_operation_id'):
                sync_info['last_operation_id'] = data['last_operation_id']
                storage.save_sync_info(sync_info)
            click.echo("⬇️  Pull completado")
        else:
            click.echo(f"❌ Pull falló: {r.status_code} {r.text}")

        # Push: enviar operaciones locales
        ops = storage.load_operations_queue()
        if ops:
            # Reescribir IDs temporales en dependencias usando mapping local
            rewritten_ops = [storage.rewrite_operation_ids(o) for o in ops]
            # Añadir base_version si la tenemos
            ops_with_versions = []
            for o in rewritten_ops:
                mn = o.get('model_name')
                obj_id = o.get('object_id')
                if o.get('operation_type') == 'update':
                    base_v = storage.get_version(mn, obj_id)
                    if base_v is not None:
                        o['base_version'] = int(base_v)
                ops_with_versions.append(o)
            payload = {
                'client_id': config.client_id,
                'operations': ops_with_versions,
            }
            pr = requests.post(f"{config.server}/api/sync/operations/", headers=headers, json=payload)
            if pr.status_code == 401 and config.refresh_token:
                if config.refresh_access_token():
                    headers = {'Authorization': f"Bearer {config.access_token}", 'Accept': 'application/json'}
                    pr = requests.post(f"{config.server}/api/sync/operations/", headers=headers, json=payload)
            if pr.status_code == 200:
                pres = pr.json()
                errors = pres.get('errors', [])
                if errors:
                    for e in errors:
                        cid = e.get('client_object_id') or e.get('object_id')
                        click.echo(f"   ❌ Op fallida (id={cid}): {e.get('error')}")
                    failed_ids = {e.get('client_object_id') or e.get('object_id') for e in errors}
                    remaining = [o for o in ops if o.get('object_id') in failed_ids]
                    if remaining:
                        with open(storage.queue_file, 'w', encoding='utf-8') as f:
                            json.dump(remaining, f, indent=2)
                    else:
                        storage.clear_operations_queue()
                    click.echo(f"⬆️  Push con errores ({len(errors)}). Cola actualizada")
                else:
                    storage.clear_operations_queue()
                    loi = pres.get('last_operation_id')
                    if loi:
                        sync_info['last_operation_id'] = loi
                        storage.save_sync_info(sync_info)
                    # Construir mapping de IDs para creates
                    id_map = {}
                    for res in pres.get('results', []):
                        if res.get('operation_type') == 'create' and res.get('status') == 'ok':
                            client_id = res.get('client_object_id')
                            server_id = (res.get('detail') or {}).get('server_id')
                            if client_id and server_id:
                                id_map[client_id] = server_id
                    if id_map:
                        storage.save_id_mapping(id_map)
                    # Actualizar versiones locales con objetos actualizados en la respuesta
                    upd = pres.get('updated_objects') or {}
                    from itertools import chain
                    updated_models = []
                    for t in upd.get('tasks') or []:
                        updated_models.append({'model_name': 'tasks.Task', 'object_id': t.get('id'), 'version': None})
                    for p in upd.get('projects') or []:
                        updated_models.append({'model_name': 'projects.Project', 'object_id': p.get('id'), 'version': None})
                    # Si el backend no manda versiones aquí, haremos un pull posterior que las traiga.
                    # Aun así guardamos entradas para que no falle get_version().
                    if updated_models:
                        storage.upsert_versions_from_list(updated_models)
                    click.echo("⬆️  Push completado")
            else:
                click.echo(f"❌ Push falló: {pr.status_code} {pr.text}")
        else:
            click.echo("⬆️  Push: sin cambios locales")

        click.echo("✅ Sync finalizado")
    except Exception as e:
        click.echo(f"❌ Error de sincronización: {e}")


@cli.group()
def projects():
    """Gestionar proyectos."""
    pass


@projects.command()
def list():
    """Listar proyectos."""
    config = Config()
    if not config.is_configured():
        click.echo("⚠ No hay sesión activa")
        click.echo("Usa: python -m cli.main login")
        return
    
    try:
        headers = get_auth_headers()
        response = requests.get(f"{config.server}/api/projects/", headers=headers)
        
        if response.status_code == 200:
            projects_data = response.json()
            
            # Manejar diferentes formatos de respuesta
            if isinstance(projects_data, dict) and 'results' in projects_data:
                projects_list = projects_data['results']
            elif isinstance(projects_data, list):
                projects_list = projects_data
            else:
                projects_list = []
            
            if projects_list:
                click.echo("📋 Proyectos:")
                for project in projects_list:
                    description = project.get('description', '')[:50]
                    click.echo(f"  • {project['name']} - {description}...")
            else:
                click.echo("📭 No hay proyectos")
        else:
            click.echo(f"❌ Error: {response.status_code}")
            click.echo(response.text)
            
    except Exception as e:
        click.echo(f"❌ Error de conexión: {e}")


@projects.command()
@click.argument('name')
@click.option('--description', default='', help='Descripción del proyecto')
@click.option('--offline/--online', default=False, help='Crear en modo offline (encolar operación)')
def create(name, description, offline):
    """Crear un nuevo proyecto."""
    config = Config()
    if not config.is_configured():
        click.echo("⚠ No hay sesión activa")
        click.echo("Usa: python -m cli.main login")
        return
    
    if offline:
        from uuid import uuid4
        storage = LocalStorage()
        temp_id = str(uuid4())
        op = {
            'operation_type': 'create',
            'model_name': 'projects.Project',
            'object_id': temp_id,
            'data': {
                'name': name,
                'description': description
            }
        }
        storage.enqueue_operation(op)
        click.echo("📝 Proyecto encolado para creación (offline)")
        click.echo(f"   ID temporal: {temp_id}")
        return

    try:
        headers = get_auth_headers()
        data = {
            'name': name,
            'description': description
        }
        response = requests.post(f"{config.server}/api/projects/", json=data, headers=headers)
        if response.status_code == 201:
            project = response.json()
            click.echo("✅ Proyecto creado")
            click.echo(f"  • Nombre: {project['name']}")
            click.echo(f"  • ID: {project['id']}")
        else:
            click.echo(f"❌ Error: {response.status_code}")
            click.echo(response.text)
    except Exception as e:
        click.echo(f"❌ Error de conexión: {e}")


@cli.group()
def tasks():
    """Gestionar tareas."""
    pass


@tasks.command()
def list():
    """Listar tareas."""
    config = Config()
    if not config.is_configured():
        click.echo("⚠ No hay sesión activa")
        click.echo("Usa: python -m cli.main login")
        return
    
    try:
        headers = get_auth_headers()
        response = requests.get(f"{config.server}/api/tasks/", headers=headers)
        
        if response.status_code == 200:
            tasks_data = response.json()
            
            # Manejar diferentes formatos de respuesta
            if isinstance(tasks_data, dict) and 'results' in tasks_data:
                tasks_list = tasks_data['results']
            elif isinstance(tasks_data, list):
                tasks_list = tasks_data
            else:
                tasks_list = []
            
            if tasks_list:
                click.echo("📋 Tareas:")
                for task in tasks_list:
                    status_emoji = {
                        'todo': '⏳',
                        'in_progress': '🔄',
                        'review': '👀',
                        'done': '✅',
                        'cancelled': '❌'
                    }.get(task.get('status', ''), '❓')
                    
                    click.echo(f"  {status_emoji} {task.get('title', 'Sin título')} - {task.get('status', 'unknown')}")
            else:
                click.echo("📭 No hay tareas")
        else:
            click.echo(f"❌ Error: {response.status_code}")
            click.echo(response.text)
            
    except Exception as e:
        click.echo(f"❌ Error de conexión: {e}")


@tasks.command()
@click.argument('title')
@click.option('--project', required=True, help='ID del proyecto')
@click.option('--description', default='', help='Descripción de la tarea')
@click.option('--priority', default='medium', type=click.Choice(['low', 'medium', 'high', 'urgent']), help='Prioridad')
@click.option('--offline/--online', default=False, help='Crear en modo offline (encolar operación)')
def create(title, project, description, priority, offline):
    """Crear una nueva tarea."""
    config = Config()
    if not config.is_configured():
        click.echo("⚠ No hay sesión activa")
        click.echo("Usa: python -m cli.main login")
        return
    
    if offline:
        from uuid import uuid4
        storage = LocalStorage()
        op = {
            'operation_type': 'create',
            'model_name': 'tasks.Task',
            'object_id': str(uuid4()),
            'data': {
                'title': title,
                'project': project,
                'description': description,
                'priority': priority
            }
        }
        storage.enqueue_operation(op)
        click.echo("📝 Tarea encolada para creación (offline)")
        return

    try:
        headers = get_auth_headers()
        data = {
            'title': title,
            'project': project,
            'description': description,
            'priority': priority
        }
        response = requests.post(f"{config.server}/api/tasks/", json=data, headers=headers)
        if response.status_code == 201:
            task = response.json()
            click.echo("✅ Tarea creada")
            click.echo(f"  • Título: {task['title']}")
            click.echo(f"  • ID: {task['id']}")
            click.echo(f"  • Estado: {task['status']}")
        else:
            click.echo(f"❌ Error: {response.status_code}")
            click.echo(response.text)
    except Exception as e:
        click.echo(f"❌ Error de conexión: {e}")


if __name__ == '__main__':
    cli() 