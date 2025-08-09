# Instalación Local de Tarebal (Sin Docker)

## 🚀 Instalación Rápida

### Paso 1: Configuración Inicial

```bash
# Ejecutar script de configuración local
python scripts/setup_local.py
```

### Paso 2: Crear Migraciones

```bash
# Crear migraciones para las aplicaciones
python manage_local.py makemigrations accounts
python manage_local.py makemigrations projects
python manage_local.py makemigrations tasks

# Aplicar migraciones
python manage_local.py migrate
```

### Paso 3: Crear Superusuario

```bash
# Crear superusuario para acceder al admin
python manage_local.py createsuperuser
```

### Paso 4: Iniciar Servidor

```bash
# Iniciar servidor de desarrollo
python manage_local.py runserver 7000
```

### Paso 5: Acceder a la Aplicación

- **Aplicación principal**: http://localhost:7000
- **Admin Django**: http://localhost:7000/admin/
- **API Documentation**: http://localhost:7000/api/docs/

## 📱 Cliente CLI

### Instalación del CLI

```bash
# Instalar cliente CLI localmente
pip install -e .

# Verificar instalación
tarebal --help
```

### Uso del CLI

```bash
# Iniciar sesión
tarebal login

# Listar proyectos
tarebal projects list

# Crear proyecto
tarebal projects create "Mi Proyecto"

# Listar tareas
tarebal tasks list

# Crear tarea
tarebal tasks create "Mi tarea" --project <project-id>
```

## 🔧 Configuración Avanzada

### Variables de Entorno

El archivo `.env` se crea automáticamente con esta configuración:

```bash
# Configuración básica
DEBUG=True
SECRET_KEY=tu-clave-secreta
ALLOWED_HOSTS=localhost,127.0.0.1

# Base de datos SQLite (desarrollo)
DATABASE_URL=sqlite:///db.sqlite3

# Email (consola para desarrollo)
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

### Estructura de Archivos

```
tarebal/
├── manage_local.py          # Script para desarrollo local
├── tarebal/
│   ├── settings.py          # Configuración de producción
│   ├── settings_local.py    # Configuración de desarrollo
│   └── ...
├── accounts/                # Gestión de usuarios
├── projects/                # Gestión de proyectos
├── tasks/                   # Gestión de tareas
├── cli/                     # Cliente CLI
└── ...
```

## 🐛 Solución de Problemas

### Error: "No module named 'django'"

```bash
# Instalar Django manualmente
pip install Django==4.2.7
```

### Error: "No module named 'rest_framework'"

```bash
# Instalar DRF manualmente
pip install djangorestframework==3.14.0
```

### Error: "No module named 'decouple'"

```bash
# Instalar python-decouple
pip install python-decouple==3.8
```

### Error de migraciones

```bash
# Eliminar migraciones existentes y recrear
rm -rf accounts/migrations/
rm -rf projects/migrations/
rm -rf tasks/migrations/

# Crear directorios de migraciones
mkdir accounts/migrations/
mkdir projects/migrations/
mkdir tasks/migrations/

# Crear archivos __init__.py
touch accounts/migrations/__init__.py
touch projects/migrations/__init__.py
touch tasks/migrations/__init__.py

# Recrear migraciones
python manage_local.py makemigrations
python manage_local.py migrate
```

### Puerto ocupado

Si el puerto 7000 está ocupado, puedes usar otro puerto:

```bash
# Usar puerto 8001
python manage_local.py runserver 8001

# O cualquier otro puerto disponible
python manage_local.py runserver 9000
```

## 📚 Características Disponibles

### ✅ Funcionalidades Básicas
- ✅ Gestión de usuarios y autenticación
- ✅ Gestión de proyectos
- ✅ Gestión de tareas
- ✅ API REST completa
- ✅ Cliente CLI funcional
- ✅ Documentación automática de API

### 🔄 En Desarrollo
- 🔄 Comentarios en tareas
- 🔄 Adjuntos de archivos
- 🔄 Notificaciones
- 🔄 Flujos de trabajo
- 🔄 Reportes
- 🔄 Sincronización offline

## 🎯 Próximos Pasos

1. **Explorar la API**: Visita http://localhost:7000/api/docs/
2. **Crear un proyecto**: Usa el admin o la API
3. **Crear tareas**: Prueba la gestión de tareas
4. **Usar el CLI**: Experimenta con el cliente de línea de comandos

## 🆘 Soporte

Si encuentras problemas:

1. Verifica que Python 3.8+ esté instalado
2. Asegúrate de que todas las dependencias estén instaladas
3. Revisa los logs en la consola
4. Consulta la documentación de Django

---

**¡Disfruta desarrollando con Tarebal!** 🚀 