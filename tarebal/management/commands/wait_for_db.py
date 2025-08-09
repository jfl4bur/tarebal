#!/usr/bin/env python
"""
Comando personalizado para esperar a que la base de datos esté lista.
"""
import time
import sys
from django.core.management.base import BaseCommand
from django.db import connections
from django.db.utils import OperationalError


class Command(BaseCommand):
    """Esperar a que la base de datos esté lista."""
    
    def handle(self, *args, **options):
        self.stdout.write('Esperando a que la base de datos esté lista...')
        
        while True:
            try:
                connection = connections['default']
                connection.cursor()
                break
            except OperationalError:
                self.stdout.write('Base de datos no disponible, esperando...')
                time.sleep(1)
        
        self.stdout.write(self.style.SUCCESS('Base de datos lista!'))
