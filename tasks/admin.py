"""
Admin para la aplicación de tareas.
"""

from django.contrib import admin
from .models import Task


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'project', 'assigned_to', 'status', 'priority', 'created_at']
    list_filter = ['status', 'priority', 'created_at', 'project']
    search_fields = ['title', 'description', 'project__name', 'assigned_to__email']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('title', 'description', 'project', 'parent')
        }),
        ('Asignación', {
            'fields': ('assigned_to', 'created_by')
        }),
        ('Estado y Prioridad', {
            'fields': ('status', 'priority')
        }),
        ('Fechas', {
            'fields': ('start_date', 'due_date', 'completed_at'),
            'classes': ('collapse',)
        }),
        ('Configuración', {
            'fields': ('is_recurring', 'recurring_pattern', 'estimated_hours'),
            'classes': ('collapse',)
        }),
        ('Etiquetas', {
            'fields': ('tags', 'labels'),
            'classes': ('collapse',)
        }),
        ('Metadatos', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    ) 