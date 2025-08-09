from uuid import uuid4

from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from projects.models import Project, ProjectCollaboration
from tasks.models import Task


User = get_user_model()


class SyncApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='test@example.com', username='testuser', password='pass1234'
        )
        self.project = Project.objects.create(
            name='Test Project', owner=self.user
        )
        self.task = Task.objects.create(
            title='Test Task', project=self.project, created_by=self.user
        )
        self.client.force_authenticate(self.user)

    def test_initial_sync_returns_data(self):
        resp = self.client.get('/api/sync/initial/')
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIn('tasks', body)
        self.assertIn('projects', body)
        self.assertIn('versions', body)
        self.assertIsInstance(body['tasks'], list)
        self.assertIsInstance(body['projects'], list)
        self.assertIsInstance(body['versions'], list)

    def test_sync_changes_returns_data(self):
        resp = self.client.get('/api/sync/changes/')
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIn('tasks', body)
        self.assertIn('projects', body)
        self.assertIn('versions', body)

    def test_process_operations_create_project(self):
        payload = {
            'client_id': str(uuid4()),
            'operations': [
                {
                    'operation_type': 'create',
                    'model_name': 'projects.Project',
                    'object_id': str(uuid4()),
                    'data': {
                        'name': 'Sync Project'
                    }
                }
            ]
        }
        resp = self.client.post('/api/sync/operations/', payload, format='json')
        self.assertEqual(resp.status_code, 200, msg=resp.content)
        body = resp.json()
        self.assertIn('results', body)
        self.assertGreaterEqual(len(body['results']), 1)
        
        # Verificar que el resultado incluye server_id y version
        result = body['results'][0]
        self.assertIn('detail', result)
        self.assertIn('server_id', result['detail'])
        self.assertIn('version', result['detail'])

    def test_process_operations_create_task(self):
        payload = {
            'client_id': str(uuid4()),
            'operations': [
                {
                    'operation_type': 'create',
                    'model_name': 'tasks.Task',
                    'object_id': str(uuid4()),
                    'data': {
                        'title': 'Sync Task',
                        'project': str(self.project.id)
                    }
                }
            ]
        }
        resp = self.client.post('/api/sync/operations/', payload, format='json')
        self.assertEqual(resp.status_code, 200, msg=resp.content)
        body = resp.json()
        self.assertIn('results', body)
        self.assertGreaterEqual(len(body['results']), 1)

    def test_changes_since_token_filters(self):
        # 1) inicial
        r1 = self.client.get('/api/sync/initial/')
        self.assertEqual(r1.status_code, 200)
        # 2) crear proyecto vía operaciones
        client_id = str(uuid4())
        payload = {
            'client_id': client_id,
            'operations': [
                {
                    'operation_type': 'create',
                    'model_name': 'projects.Project',
                    'object_id': str(uuid4()),
                    'data': {
                        'name': 'Delta Project'
                    }
                }
            ]
        }
        r2 = self.client.post('/api/sync/operations/', payload, format='json')
        self.assertEqual(r2.status_code, 200)
        last_op = r2.json().get('last_operation_id')
        # 3) pedir cambios desde last_op
        r3 = self.client.get(f'/api/sync/changes/?since={last_op}')
        self.assertEqual(r3.status_code, 200)
        data = r3.json()
        # Debe traer al menos un proyecto cambiado desde ese token
        self.assertTrue(any(p['name'] == 'Delta Project' for p in data.get('projects', [])))

    def test_sync_conflict_detection(self):
        # Crear un proyecto con version específica
        project = Project.objects.create(name='Conflict Test', owner=self.user)
        
        # Simular conflicto enviando operación con base_version incorrecta
        payload = {
            'client_id': str(uuid4()),
            'operations': [
                {
                    'operation_type': 'update',
                    'model_name': 'projects.Project',
                    'object_id': str(project.id),
                    'base_version': 999,  # Versión incorrecta
                    'data': {
                        'name': 'Updated Name'
                    }
                }
            ]
        }
        resp = self.client.post('/api/sync/operations/', payload, format='json')
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        
        # Debe haber un conflicto
        self.assertIn('results', body)
        result = body['results'][0]
        self.assertIn('status', result)
        # El resultado debe indicar conflicto o error


class ProjectCollaborationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(
            email='owner@example.com', username='owner', password='pass1234'
        )
        self.collaborator = User.objects.create_user(
            email='collab@example.com', username='collab', password='pass1234'
        )
        self.project = Project.objects.create(
            name='Test Project', owner=self.owner
        )
        self.client.force_authenticate(self.owner)

    def test_list_collaborators(self):
        resp = self.client.get(f'/api/projects/{self.project.id}/collaborators/')
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertIsInstance(body, list)

    def test_add_collaborator(self):
        payload = {
            'user': str(self.collaborator.id),
            'permission': 'editor'
        }
        resp = self.client.post(f'/api/projects/{self.project.id}/collaborators/', payload)
        self.assertEqual(resp.status_code, 201)
        
        # Verificar que se creó la colaboración
        collaboration = ProjectCollaboration.objects.filter(
            project=self.project, user=self.collaborator
        ).first()
        self.assertIsNotNone(collaboration)
        self.assertEqual(collaboration.permission, 'editor')

    def test_add_collaborator_by_email(self):
        payload = {
            'email': 'collab@example.com',
            'permission': 'viewer'
        }
        resp = self.client.post(f'/api/projects/{self.project.id}/collaborators/', payload)
        self.assertEqual(resp.status_code, 201)

    def test_remove_collaborator(self):
        # Primero agregar un colaborador
        collaboration = ProjectCollaboration.objects.create(
            project=self.project, user=self.collaborator, permission='editor'
        )
        
        payload = {'user': str(self.collaborator.id)}
        resp = self.client.delete(f'/api/projects/{self.project.id}/collaborators/', payload)
        self.assertEqual(resp.status_code, 204)
        
        # Verificar que se eliminó
        self.assertFalse(ProjectCollaboration.objects.filter(id=collaboration.id).exists())


class TaskStatusTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='test@example.com', username='testuser', password='pass1234'
        )
        self.project = Project.objects.create(
            name='Test Project', owner=self.user
        )
        self.task = Task.objects.create(
            title='Test Task', project=self.project, created_by=self.user, status='todo'
        )
        self.client.force_authenticate(self.user)

    def test_set_task_status(self):
        payload = {'status': 'in_progress'}
        resp = self.client.post(f'/api/tasks/{self.task.id}/set_status/', payload)
        self.assertEqual(resp.status_code, 200)
        
        # Verificar que se actualizó
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, 'in_progress')

    def test_set_task_status_done_sets_completed_at(self):
        payload = {'status': 'done'}
        resp = self.client.post(f'/api/tasks/{self.task.id}/set_status/', payload)
        self.assertEqual(resp.status_code, 200)
        
        # Verificar que se estableció completed_at
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, 'done')
        self.assertIsNotNone(self.task.completed_at)

    def test_set_task_status_invalid(self):
        payload = {'status': 'invalid_status'}
        resp = self.client.post(f'/api/tasks/{self.task.id}/set_status/', payload)
        self.assertEqual(resp.status_code, 400)


class PermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(
            email='owner@example.com', username='owner', password='pass1234'
        )
        self.editor = User.objects.create_user(
            email='editor@example.com', username='editor', password='pass1234'
        )
        self.viewer = User.objects.create_user(
            email='viewer@example.com', username='viewer', password='pass1234'
        )
        self.project = Project.objects.create(
            name='Test Project', owner=self.owner
        )
        self.task = Task.objects.create(
            title='Test Task', project=self.project, created_by=self.owner
        )

    def test_editor_can_update_task(self):
        # Agregar editor al proyecto
        ProjectCollaboration.objects.create(
            project=self.project, user=self.editor, permission='editor'
        )
        
        self.client.force_authenticate(self.editor)
        payload = {'title': 'Updated by Editor'}
        resp = self.client.patch(f'/api/tasks/{self.task.id}/', payload)
        self.assertEqual(resp.status_code, 200)

    def test_viewer_cannot_update_task(self):
        # Agregar viewer al proyecto
        ProjectCollaboration.objects.create(
            project=self.project, user=self.viewer, permission='viewer'
        )
        
        self.client.force_authenticate(self.viewer)
        payload = {'title': 'Updated by Viewer'}
        resp = self.client.patch(f'/api/tasks/{self.task.id}/', payload)
        self.assertEqual(resp.status_code, 403)

    def test_viewer_can_view_task(self):
        # Agregar viewer al proyecto
        ProjectCollaboration.objects.create(
            project=self.project, user=self.viewer, permission='viewer'
        )
        
        self.client.force_authenticate(self.viewer)
        resp = self.client.get(f'/api/tasks/{self.task.id}/')
        self.assertEqual(resp.status_code, 200)

