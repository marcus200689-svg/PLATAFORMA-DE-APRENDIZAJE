from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Configuración de seguridad para desarrollo
SECRET_KEY = "django-insecure-cambiar-esta-clave-en-produccion"

DEBUG = True



# Aplicaciones instaladas
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "rest_framework",

    "apps.usuarios.apps.UsuariosConfig",
    "apps.academico.apps.AcademicoConfig",
    "apps.evaluaciones.apps.EvaluacionesConfig",
    "apps.resultados.apps.ResultadosConfig",
    "apps.recomendaciones.apps.RecomendacionesConfig",
]

# Middleware
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# Configuración principal del proyecto
ROOT_URLCONF = "config.urls"

# Plantillas HTML
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# Más adelante configuraremos MySQL.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": "plataforma_aprendizaje",
        "USER": "root",
        "PASSWORD": "mysql",
        "HOST": "127.0.0.1",
        "PORT": "3306",
        "OPTIONS": {
            "charset": "utf8mb4",
        },
    },
    "sqlite_respaldo": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    },
}



# Modelo de usuario personalizado
AUTH_USER_MODEL = "usuarios.Usuario"

# Validación de contraseñas
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]

# Idioma y zona horaria
LANGUAGE_CODE = "es-mx"

TIME_ZONE = "America/Merida"

USE_I18N = True
USE_TZ = True

# Archivos estáticos
STATIC_URL = 'static/'
STATICFILES_DIRS = [
    BASE_DIR / "static",
]

# Tipo de clave primaria por defecto
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Configuración de inicio y cierre de sesión
LOGIN_URL = "usuarios:login"
LOGIN_REDIRECT_URL = "inicio"
LOGOUT_REDIRECT_URL = "inicio"

ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
#ALLOWED_HOSTS = [
 #   'localhost',
  #  '127.0.0.1',
   # '192.168.0.162',
#]