# Guía de Inicio Rápido - Tarebal

## 🚀 Instalación Rápida

### Opción 1: Con Docker (Recomendado)

```bash
# 1. Clonar el repositorio
git clone https://github.com/tarebal/tarebal.git
cd tarebal

# 2. Ejecutar script de configuración
python scripts/setup.py

# 3. Iniciar servicios
docker-compose up -d

# 4. Acceder a la aplicación
# Abrir http://localhost:8000 en tu navegador
```

### Opción 2: Instalación Manual

```bash
# 1. Clonar el repositorio
git clone https://github.com/tarebal/tarebal.git
cd tarebal

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar base de datos PostgreSQL
# Crear base de datos 'tarebal' con usuario 'tarebal_user'

# 5. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus configuraciones

# 6. Ejecutar migraciones
python manage.py migrate

# 7. Crear superusuario
python manage.py createsuperuser

# 8. Iniciar servidor
python manage.py runserver
```

## 📱 Cliente CLI

### Instalación del CLI

```bash
# Instalar cliente CLI
pip install -e .

# O instalar desde PyPI (cuando esté disponible)
pip install tarebal-cli
```

### Uso del CLI

```bash
# Iniciar sesión
tarebal login

# Listar proyectos
tarebal projects list

# Crear proyecto
tarebal projects create "Mi Proyecto" --description "Descripción del proyecto"

# Listar tareas
tarebal tasks list

# Crear tarea
tarebal tasks create "Mi tarea" --project <project-id> --priority high

# Sincronizar datos
tarebal sync

# Ver dashboard
tarebal dashboard
```

## 🎯 Primeros Pasos

### 1. Crear tu Primer Proyecto

1. Accede a http://localhost:8000
2. Inicia sesión con tu cuenta
3. Haz clic en "Nuevo Proyecto"
4. Completa la información básica

### 2. Crear Tareas

1. Dentro de tu proyecto, haz clic en "Nueva Tarea"
2. Completa el título y descripción
3. Asigna prioridad y fecha de vencimiento
4. Asigna la tarea a un miembro del equipo

### 3. Usar Vistas Diferentes

- **Kanban**: Vista visual con columnas
- **Lista**: Vista estructurada de tareas
- **Calendario**: Vista temporal de tareas
- **Gantt**: Diagrama de dependencias

### 4. Colaborar en Equipo

1. Invita miembros a tu proyecto
2. Asigna roles y permisos
3. Comparte comentarios en tareas
4. Adjunta archivos relevantes

## 🔧 Configuración Avanzada

### Variables de Entorno

```bash
# Configuración de base de datos
DATABASE_URL=postgresql://user:password@localhost:5432/tarebal

# Configuración de Redis
REDIS_URL=redis://localhost:6379/0

# Configuración de Elasticsearch
ELASTICSEARCH_URL=http://localhost:9200

# Configuración de email
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=tu-email@gmail.com
EMAIL_HOST_PASSWORD=tu-password
```

### Configuración de Producción

1. Cambiar `DEBUG=False` en settings
2. Configurar `ALLOWED_HOSTS`
3. Usar HTTPS con certificados SSL
4. Configurar backup de base de datos
5. Configurar monitoreo y logs

## 📚 Características Principales

### ✅ Gestión de Tareas
- Crear, editar, eliminar tareas
- Subtareas y dependencias
- Prioridades y etiquetas
- Comentarios y adjuntos
- Tareas recurrentes

### ✅ Gestión de Proyectos
- Múltiples proyectos
- Jerarquía de proyectos
- Colaboración en equipo
- Plantillas personalizables

### ✅ Vistas Personalizables
- Tableros Kanban
- Vistas de lista
- Calendario
- Diagramas de Gantt

### ✅ Funcionalidad Offline
- Trabajo sin conexión
- Sincronización automática
- Resolución de conflictos

### ✅ Cliente CLI
- Gestión desde terminal
- Sincronización automática
- Scripts personalizables

## 🆘 Soporte

### Documentación
- [Documentación Completa](https://docs.tarebal.com)
- [API Reference](https://docs.tarebal.com/api)
- [Guías de Usuario](https://docs.tarebal.com/guides)

### Comunidad
- [GitHub Issues](https://github.com/tarebal/tarebal/issues)
- [Discord](https://discord.gg/tarebal)
- [Reddit](https://reddit.com/r/tarebal)

### Contribuir
1. Fork el proyecto
2. Crea una rama para tu feature
3. Commit tus cambios
4. Push a la rama
5. Abre un Pull Request

## 📄 Licencia

Tarebal está bajo la Licencia MIT. Ver [LICENSE](LICENSE) para más detalles.

---

**¡Disfruta usando Tarebal para gestionar tus tareas y proyectos!** 🎉 