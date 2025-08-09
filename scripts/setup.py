#!/usr/bin/env python3
"""
Script de configuración inicial para Tarebal.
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
    """Crear archivo .env con configuración básica."""
    env_content = f"""# Configuración de Tarebal
DEBUG=True
SECRET_KEY={generate_secret_key()}
ALLOWED_HOSTS=localhost,127.0.0.1

# Base de datos
DB_NAME=tarebal
DB_USER=tarebal_user
DB_PASSWORD=tarebal_password
DB_HOST=localhost
DB_PORT=5432

# Redis
REDIS_URL=redis://localhost:6379/0

# Elasticsearch
ELASTICSEARCH_URL=http://localhost:9200

# Email (configurar según necesidad)
EMAIL_HOST=localhost
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=

# Configuración de desarrollo
DATABASE_URL=postgresql://tarebal_user:tarebal_password@localhost:5432/tarebal
"""
    
    with open('.env', 'w') as f:
        f.write(env_content)
    
    print("✓ Archivo .env creado")

def check_dependencies():
    """Verificar dependencias del sistema."""
    print("Verificando dependencias...")
    
    # Verificar Python
    if sys.version_info < (3, 8):
        print("✗ Python 3.8+ es requerido")
        return False
    
    print("✓ Python", sys.version.split()[0])
    
    # Verificar Docker
    try:
        result = subprocess.run(['docker', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print("✓ Docker encontrado")
        else:
            print("✗ Docker no encontrado")
            return False
    except FileNotFoundError:
        print("✗ Docker no encontrado")
        return False
    
    # Verificar Docker Compose
    try:
        result = subprocess.run(['docker-compose', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print("✓ Docker Compose encontrado")
        else:
            print("✗ Docker Compose no encontrado")
            return False
    except FileNotFoundError:
        print("✗ Docker Compose no encontrado")
        return False
    
    return True

def create_directories():
    """Crear directorios necesarios."""
    directories = [
        'logs',
        'static',
        'media',
        'nginx/ssl',
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    
    print("✓ Directorios creados")

def setup_database():
    """Configurar base de datos."""
    print("Configurando base de datos...")
    
    try:
        # Ejecutar migraciones
        subprocess.run([sys.executable, 'manage.py', 'migrate'], check=True)
        print("✓ Migraciones aplicadas")
        
        # Crear superusuario
        print("\nCrear superusuario:")
        subprocess.run([sys.executable, 'manage.py', 'createsuperuser'], check=True)
        
    except subprocess.CalledProcessError as e:
        print(f"✗ Error configurando base de datos: {e}")
        return False
    
    return True

def main():
    """Función principal."""
    print("🚀 Configuración inicial de Tarebal")
    print("=" * 40)
    
    # Verificar dependencias
    if not check_dependencies():
        print("\n❌ Dependencias no satisfechas. Por favor instala las dependencias requeridas.")
        sys.exit(1)
    
    # Crear archivo .env
    if not os.path.exists('.env'):
        create_env_file()
    else:
        print("✓ Archivo .env ya existe")
    
    # Crear directorios
    create_directories()
    
    # Instalar dependencias de Python
    print("\nInstalando dependencias de Python...")
    try:
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], check=True)
        print("✓ Dependencias instaladas")
    except subprocess.CalledProcessError as e:
        print(f"✗ Error instalando dependencias: {e}")
        sys.exit(1)
    
    # Configurar base de datos
    if not setup_database():
        sys.exit(1)
    
    print("\n🎉 ¡Configuración completada!")
    print("\nPara iniciar Tarebal:")
    print("1. Con Docker: docker-compose up -d")
    print("2. Sin Docker: python manage.py runserver")
    print("\nAccede a: http://localhost:8000")

if __name__ == '__main__':
    main() 