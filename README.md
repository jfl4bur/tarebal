# Tarebal

**Tarebal** es una solución integral de gestión de tareas y proyectos autoalojable que empodera a individuos y equipos con control total sobre sus datos y flujos de trabajo visuales altamente personalizables.

## 🚀 Características Principales

- **🔐 Autoalojable** - Control total sobre tus datos
- **📱 Funcionalidad Offline** - Trabaja sin conexión con sincronización automática
- **🔄 Sincronización Híbrida** - Protocolo personalizado para máxima eficiencia
- **👥 Colaboración en Tiempo Real** - Permisos granulares por proyecto
- **📊 Vistas Personalizables** - Kanban, Lista, Gantt y más
- **🔧 CLI Robusto** - Interfaz de línea de comandos completa
- **🐳 Docker Ready** - Despliegue simplificado con contenedores

## 🏗️ Arquitectura

- **Backend**: Django 4.2 + Django REST Framework
- **Base de Datos**: PostgreSQL (producción) / SQLite (desarrollo)
- **Cache**: Redis
- **Frontend**: HTML/CSS/JavaScript con Tailwind CSS
- **CLI**: Python con Click
- **Contenedores**: Docker + Docker Compose

## 🚀 Instalación Rápida

### Con Docker (Recomendado)

```bash
# Clonar el repositorio
git clone https://github.com/tarebal/tarebal.git
cd tarebal

# Iniciar con Docker Compose
docker-compose up -d

# Acceder a la aplicación
open http://localhost
```

### Instalación Manual

```bash
# Clonar el repositorio
git clone https://github.com/tarebal/tarebal.git
cd tarebal

# Crear entorno virtual
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# o
.\.venv\Scripts\activate  # Windows

# Instalar dependencias
pip install -r requirements_local.txt

# Configurar base de datos
python manage_local.py makemigrations
python manage_local.py migrate

# Crear superusuario
python manage_local.py createsuperuser

# Iniciar servidor
python manage_local.py runserver
```

## 📦 CLI

### Instalación del CLI

```bash
# Desde el repositorio
cd cli
pip install -e .

# O directamente
pip install git+https://github.com/tarebal/tarebal.git#subdirectory=cli
```

### Uso del CLI

```bash
# Login
tarebal login --server http://localhost:8000

# Crear proyecto
tarebal projects create "Mi Proyecto"

# Crear tarea (online)
tarebal tasks create "Mi Tarea" --project <project-id>

# Crear tarea (offline)
tarebal tasks create "Mi Tarea" --project <project-id> --offline

# Sincronizar cambios
tarebal sync

# Listar proyectos
tarebal projects list

# Listar tareas
tarebal tasks list
```

## 🧪 Tests

```bash
# Ejecutar todos los tests
python manage_local.py test

# Tests de la API
python manage_local.py test tasks.tests.test_sync_api

# Tests del CLI
python manage_local.py test cli.tests.test_cli_integration

# Tests con cobertura
coverage run --source='.' manage_local.py test
coverage report
coverage html
```

## 🔧 Desarrollo

### Estructura del Proyecto

```
tarebal/
├── tarebal/              # Configuración principal de Django
├── accounts/             # Gestión de usuarios
├── projects/             # Gestión de proyectos
├── tasks/                # Gestión de tareas
│   ├── sync_models.py    # Modelos de sincronización
│   ├── sync_views.py     # Vistas de sincronización
│   └── tests/            # Tests de la API
├── cli/                  # Cliente de línea de comandos
│   ├── main.py          # Comandos principales
│   ├── config.py        # Configuración
│   ├── storage.py       # Almacenamiento local
│   └── tests/           # Tests del CLI
├── templates/            # Plantillas HTML
├── static/              # Archivos estáticos
└── docs/                # Documentación
```

### Variables de Entorno

```bash
# Desarrollo
DEBUG=True
SECRET_KEY=your-secret-key
DATABASE_URL=sqlite:///db.sqlite3

# Producción
DEBUG=False
SECRET_KEY=your-production-secret-key
DATABASE_URL=postgres://user:pass@host:port/db
REDIS_URL=redis://localhost:6379/0
```

## 🐳 Docker

### Desarrollo

```bash
# Construir imagen
docker build -t tarebal:dev .

# Ejecutar con docker-compose
docker-compose up -d

# Ver logs
docker-compose logs -f web
```

### Producción

```bash
# Construir imagen de producción
docker build -t tarebal:prod .

# Ejecutar con variables de producción
docker run -d \
  -p 8000:8000 \
  -e DEBUG=False \
  -e DATABASE_URL=postgres://... \
  tarebal:prod
```

## 🔄 CI/CD

El proyecto incluye un pipeline completo de CI/CD con GitHub Actions:

- **Tests Automatizados** en Ubuntu, Windows y macOS
- **Análisis de Seguridad** con Bandit y Safety
- **Linting** con Flake8, Black e isort
- **Build de Docker** automático
- **Build del CLI** para distribución

### Estado del Pipeline

[![CI/CD Pipeline](https://github.com/tarebal/tarebal/workflows/CI%2FCD%20Pipeline/badge.svg)](https://github.com/tarebal/tarebal/actions)

## 📚 API

### Documentación

- **Swagger UI**: http://localhost:8000/api/docs/
- **ReDoc**: http://localhost:8000/api/redoc/
- **OpenAPI**: http://localhost:8000/api/openapi.yaml

### Endpoints Principales

```bash
# Autenticación
POST /api/token/
POST /api/token/refresh/

# Proyectos
GET    /api/projects/
POST   /api/projects/
GET    /api/projects/{id}/
PUT    /api/projects/{id}/
DELETE /api/projects/{id}/

# Tareas
GET    /api/tasks/
POST   /api/tasks/
GET    /api/tasks/{id}/
PUT    /api/tasks/{id}/
DELETE /api/tasks/{id}/

# Sincronización
GET    /api/sync/initial/
GET    /api/sync/changes/
POST   /api/sync/operations/
GET    /api/sync/state/
```

## 🤝 Contribuir

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

### Guías de Contribución

- [Guía de Desarrollo](docs/development.md)
- [Guía de Tests](docs/testing.md)
- [Guía de API](docs/api.md)
- [Guía de CLI](docs/cli.md)

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver el archivo [LICENSE](LICENSE) para más detalles.

## 🆘 Soporte

- **Documentación**: [docs.tarebal.com](https://docs.tarebal.com)
- **Issues**: [GitHub Issues](https://github.com/tarebal/tarebal/issues)
- **Discusiones**: [GitHub Discussions](https://github.com/tarebal/tarebal/discussions)
- **Email**: team@tarebal.com

## 🙏 Agradecimientos

- Django y su ecosistema
- La comunidad de Python
- Todos los contribuidores del proyecto

---

**Tarebal** - Control total sobre tus tareas y proyectos 🚀 