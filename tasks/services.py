from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from django.utils import timezone
from .models import Task


class RecurringTaskService:
    """Servicio para manejar la lógica de tareas recurrentes"""
    
    @staticmethod
    def create_recurring_instances(task):
        """Crea las próximas instancias de una tarea recurrente"""
        if not task.is_recurring or not task.recurring_pattern:
            return
            
        pattern = task.recurring_pattern
        pattern_type = pattern.get('type', 'daily')
        interval = pattern.get('interval', 1)
        
        # Calcular la próxima fecha basada en la fecha de vencimiento actual
        current_due_date = task.due_date or timezone.now()
        next_date = RecurringTaskService._calculate_next_date(
            current_due_date,
            pattern_type,
            interval
        )
        
        # Crear la próxima instancia
        next_task = Task.objects.create(
            title=task.title,
            description=task.description,
            project=task.project,
            created_by=task.created_by,  # Usar el objeto User directamente
            status='todo',
            priority=task.priority,
            due_date=next_date,
            is_recurring=True,
            recurring_pattern=pattern,
            parent_recurring_task=task,
            next_due_date=RecurringTaskService._calculate_next_date(
                next_date, pattern_type, interval
            )
        )
        
        return next_task
    
    @staticmethod
    def _calculate_next_date(current_date, pattern_type, interval):
        """Calcula la próxima fecha basada en el patrón de recurrencia"""
        if pattern_type == 'daily':
            return current_date + timedelta(days=interval)
        elif pattern_type == 'weekly':
            return current_date + timedelta(weeks=interval)
        elif pattern_type == 'monthly':
            return current_date + relativedelta(months=interval)
        elif pattern_type == 'yearly':
            return current_date + relativedelta(years=interval)
        else:
            return current_date + timedelta(days=1)
    
    @staticmethod
    def process_completed_recurring_task(task):
        """Procesa una tarea recurrente completada y crea la siguiente instancia"""
        if not task.is_recurring:
            return
            
        # Crear la próxima instancia
        RecurringTaskService.create_recurring_instances(task)
    
    @staticmethod
    def get_recurring_summary(task):
        """Obtiene un resumen de la configuración de recurrencia"""
        if not task.is_recurring or not task.recurring_pattern:
            return None
            
        pattern = task.recurring_pattern
        pattern_type = pattern.get('type', 'daily')
        interval = pattern.get('interval', 1)
        
        type_names = {
            'daily': 'diaria',
            'weekly': 'semanal', 
            'monthly': 'mensual',
            'yearly': 'anual'
        }
        
        return {
            'type': type_names.get(pattern_type, pattern_type),
            'interval': interval,
            'next_due': task.next_due_date
        }


class TaskDependencyService:
    """Servicio para manejar dependencias entre tareas"""
    
    @staticmethod
    def can_start_task(task):
        """Verifica si una tarea puede comenzar basada en sus dependencias"""
        # TODO: Implementar lógica de dependencias
        return True
    
    @staticmethod
    def get_blocked_tasks():
        """Obtiene tareas que están bloqueadas por dependencias"""
        # TODO: Implementar lógica de dependencias
        return Task.objects.none()


class TaskAutomationService:
    """Servicio para automatizaciones de tareas"""
    
    @staticmethod
    def apply_automation_rules(task):
        """Aplica reglas de automatización a una tarea"""
        # TODO: Implementar reglas de automatización
        pass
    
    @staticmethod
    def send_reminders():
        """Envía recordatorios para tareas próximas a vencer"""
        # TODO: Implementar sistema de recordatorios
        pass 