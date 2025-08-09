#!/usr/bin/env python3
"""
Script de configuración local para Tarebal (sin Docker).
"""

import os
import sys
import subprocess
import secrets
from pathlib import Path

def generate_secret_key():
    """Generar una clave secreta segura."""
    return secrets.token_urlsafe(50)

def create_env_file():
    """Crear archivo .env con configuración básica para desarrollo local."""
    env_content = f"""# Configuración de Tarebal - Desarrollo Local
DEBUG=True
SECRET_KEY={generate_secret_key()}
ALLOWED_HOSTS=localhost,127.0.0.1

# Base de datos SQLite (para desarrollo)
DATABASE_URL=sqlite:///db.sqlite3

# Redis (opcional para desarrollo)
REDIS_URL=redis://localhost:6379/0

# Elasticsearch (opcional para desarrollo)
ELASTICSEARCH_URL=http://localhost:9200

# Email (configurar según necesidad)
EMAIL_HOST=localhost
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=

# Configuración de desarrollo
DB_NAME=tarebal
DB_USER=tarebal_user
DB_PASSWORD=tarebal_password
DB_HOST=localhost
DB_PORT=5432
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print("✓ Archivo .env creado para desarrollo local")

def check_dependencies():
    """Verificar dependencias del sistema."""
    print("Verificando dependencias...")
    
    # Verificar Python
    if sys.version_info < (3, 8):
        print("✗ Python 3.8+ es requerido")
        return False
    
    print("✓ Python", sys.version.split()[0])
    
    # Verificar pip
    try:
        subprocess.run([sys.executable, '-m', 'pip', '--version'], check=True, capture_output=True)
        print("✓ pip encontrado")
    except subprocess.CalledProcessError:
        print("✗ pip no encontrado")
        return False
    
    return True

def create_directories():
    """Crear directorios necesarios."""
    directories = [
        'logs',
        'static',
        'media',
        'migrations',
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    print("✓ Directorios creados")

def install_dependencies():
    """Instalar dependencias de Python."""
    print("Instalando dependencias de Python...")
    
    try:
        # Instalar dependencias básicas para desarrollo (versiones actualizadas)
        basic_requirements = [
            'Django==4.2.7',
            'djangorestframework==3.14.0',
            'django-cors-headers==4.3.1',
            'django-filter==23.3',
            'djangorestframework-simplejwt==5.3.0',
            'python-decouple==3.8',
            'Pillow>=10.1.0',  # Versión más reciente compatible con Python 3.13
            'click==8.1.7',
            'requests==2.31.0',
            'rich==13.7.0',
            'drf-spectacular==0.26.5',
        ]
        
        for req in basic_requirements:
            print(f"Instalando {req}...")
            subprocess.run([sys.executable, '-m', 'pip', 'install', req], check=True)
        
        print("✓ Dependencias básicas instaladas")
        
        # Preguntar si instalar dependencias opcionales
        install_optional = input("\n¿Instalar dependencias opcionales? (Redis, Elasticsearch) [y/N]: ").lower().strip()
        
        if install_optional == 'y':
            optional_requirements = [
                'redis==5.0.1',
                'celery==5.3.4',
                'django-haystack==3.2.1',
                'elasticsearch==8.11.0',
            ]
            
            for req in optional_requirements:
                print(f"Instalando {req}...")
                subprocess.run([sys.executable, '-m', 'pip', 'install', req], check=True)
            
            print("✓ Dependencias opcionales instaladas")
        
    except subprocess.CalledProcessError as e:
        print(f"✗ Error instalando dependencias: {e}")
        print("\n💡 Intenta instalar las dependencias manualmente:")
        print("pip install Django==4.2.7 djangorestframework==3.14.0 django-cors-headers==4.3.1")
        print("pip install django-filter==23.3 djangorestframework-simplejwt==5.3.0 python-decouple==3.8")
        print("pip install Pillow click==8.1.7 requests==2.31.0 rich==13.7.0 drf-spectacular==0.26.5")
        return False
    
    return True

def setup_database():
    """Configurar base de datos."""
    print("Configurando base de datos...")
    
    try:
        # Ejecutar migraciones
        subprocess.run([sys.executable, 'manage_local.py', 'makemigrations'], check=True)
        print("✓ Migraciones creadas")
        
        subprocess.run([sys.executable, 'manage_local.py', 'migrate'], check=True)
        print("✓ Migraciones aplicadas")
        
        # Crear superusuario
        print("\nCrear superusuario (opcional):")
        create_superuser = input("¿Crear superusuario? [Y/n]: ").lower().strip()
        
        if create_superuser != 'n':
            subprocess.run([sys.executable, 'manage_local.py', 'createsuperuser'], check=True)
            print("✓ Superusuario creado")
        
    except subprocess.CalledProcessError as e:
        print(f"✗ Error configurando base de datos: {e}")
        print("\n💡 Intenta ejecutar manualmente:")
        print("python manage_local.py makemigrations")
        print("python manage_local.py migrate")
        return False
    
    return True

def create_management_commands():
    """Crear comandos de gestión personalizados."""
    
    # Crear comando wait_for_db
    wait_for_db_content = '''#!/usr/bin/env python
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
'''
    
    # Crear directorio para comandos personalizados
    commands_dir = Path('tarebal/management/commands')
    commands_dir.mkdir(parents=True, exist_ok=True)
    
    # Crear archivo __init__.py
    (commands_dir / '__init__.py').touch()
    
    # Crear comando wait_for_db
    with open(commands_dir / 'wait_for_db.py', 'w') as f:
        f.write(wait_for_db_content)
    
    print("✓ Comandos de gestión creados")

def main():
    """Función principal."""
    print("🚀 Configuración local de Tarebal")
    print("=" * 40)
    
    # Verificar dependencias
    if not check_dependencies():
        print("\n❌ Dependencias no satisfechas.")
        sys.exit(1)
    
    # Crear archivo .env
    if not os.path.exists('.env'):
        create_env_file()
    else:
        print("✓ Archivo .env ya existe")
    
    # Crear directorios
    create_directories()
    
    # Instalar dependencias
    if not install_dependencies():
        sys.exit(1)
    
    # Crear comandos de gestión
    create_management_commands()
    
    # Configurar base de datos
    if not setup_database():
        sys.exit(1)
    
    print("\n🎉 ¡Configuración local completada!")
    print("\nPara iniciar Tarebal:")
    print("python manage_local.py runserver")
    print("\nAccede a: http://localhost:8000")
    print("\nPara el admin: http://localhost:8000/admin/")

if __name__ == '__main__':
    main() 