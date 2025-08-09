"""
URLs para sincronización de tareas.
"""

from django.urls import path
from .sync_views import SyncInitialView, SyncChangesView, SyncProcessView, SyncStateView

urlpatterns = [
    path('sync/initial/', SyncInitialView.as_view(), name='sync-initial'),
    path('sync/changes/', SyncChangesView.as_view(), name='sync-changes'),
    path('sync/operations/', SyncProcessView.as_view(), name='sync-process'),
    path('sync/state/', SyncStateView.as_view(), name='sync-state'),
]