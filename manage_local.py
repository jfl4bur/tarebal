#!/usr/bin/env python
"""
Script de gestión para desarrollo local de Tarebal.
"""

import os
import sys

# Configurar variables de entorno para desarrollo local
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tarebal.settings_local')

if __name__ == '__main__':
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv) 