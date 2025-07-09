from pathlib import Path
from os import getenv, path
import dotenv
from datetime import timedelta

BASE_DIR = Path(__file__).resolve().parent.parent
dotenv_file = BASE_DIR / '.env.local'

if path.isfile(dotenv_file):
    dotenv.load_dotenv(dotenv_file)

# SECURITY SETTINGS
SECRET_KEY = getenv('DJANGO_SECRET_KEY')
DEBUG = getenv('DJANGO_DEBUG', 'False') == 'True'
ALLOWED_HOSTS = getenv('DJANGO_ALLOWED_HOSTS', '').split(',')

# Application Definition
INSTALLED_APPS = [
    'jazzmin',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'corsheaders',
    'rest_framework',
    'rest_framework.authtoken',
    'drf_yasg',
    'djoser',
    'accounts',
    'case',
    'search',
    'highlight',
    'analytics',
    'task',
    'logs',
    'contact',
    # 'dashboard',
    'statute',

]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    "corsheaders.middleware.CorsMiddleware",
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'accounts.middleware.UpdateLastActivityMiddleware'
]

ROOT_URLCONF = 'config.urls'

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOWED_ORIGINS = getenv('CORS_ALLOWED_ORIGINS', '').split(',')
CSRF_TRUSTED_ORIGINS = [
    "http://192.168.1.65:3000",
    "http://10.160.153.135:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3000",
]

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# JWT Settings
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=30),
    'ROTATE_REFRESH_TOKENS': False,
    'BLACKLIST_AFTER_ROTATION': False,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
        'ACCESS_TOKEN_HTTP_ONLY': True,
    'REFRESH_TOKEN_HTTP_ONLY': True,
}

COOKIE_SECURE = not DEBUG

# DJOSER Settings
DJOSER = {
    'PASSWORD_RESET_CONFIRM_URL': '/reset-password/{uid}/{token}',
    'LOGIN_FIELD': 'email',
    "PERMISSIONS": {
        "user_create": ["rest_framework.permissions.AllowAny"],
        "user_list": ["rest_framework.permissions.IsAdminUser"],
        "activation": ["rest_framework.permissions.AllowAny"]
    },
    'SERIALIZERS': {
        "user": "accounts.serializers.UserSerializer",
        "current_user": "accounts.serializers.UserSerializer",
        "user_create": "accounts.serializers.UserCreateSerializer",
    },
    'ACTIVATION_URL': 'activate/{uid}/{token}',
    'SEND_ACTIVATION_EMAIL': True,

    'SEND_CONFIRMATION_EMAIL': True,

    'SEND_PASSWORD_RESET_EMAIL': True,
    'EMAIL': {
        'activation': 'accounts.email.CustomActivationEmail',
        'password_reset':'accounts.email.CustomPasswordResetEmail'
    },
}

# Email Config
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
# EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
EMAIL_HOST = getenv('EMAIL_HOST')
EMAIL_PORT = getenv('EMAIL_PORT')
EMAIL_HOST_USER = getenv('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = getenv('EMAIL_HOST_PASSWORD')
EMAIL_USE_TLS = getenv('EMAIL_USE_TLS', 'True') == 'True'
DEFAULT_FROM_EMAIL = getenv('DEFAULT_FROM_EMAIL')
SITE_NAME = getenv('SITE_NAME', 'EmpowerLawPH')
DOMAIN = getenv('DOMAIN', '127.0.0.1:3000')

# REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'accounts.auth_backends.JWTAuthFromCookie',
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}

AUTHENTICATION_BACKENDS = [
    'accounts.auth_backends.RoleBasedAuthBackend',
    'django.contrib.auth.backends.ModelBackend',
]

# Database Configuration
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': getenv('DB_NAME'),
        'USER': getenv('DB_USER'),
        'PASSWORD': getenv('DB_PASSWORD'),
        'HOST': getenv('DB_HOST'),
        'PORT': getenv('DB_PORT'),
    }
}

# Swagger Docs
SWAGGER_SETTINGS = {
    "SECURITY_DEFINITIONS": {
        "Bearer": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "Enter: **Bearer <JWT Token>**",
        }
    },
    "USE_SESSION_AUTH": False,
}

# Localization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Manila'
USE_I18N = True
USE_TZ = True

# Static and Media
STATIC_URL = '/static/'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
STATICFILES_DIRS = [
    BASE_DIR / "static",
]

# Defaults
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
AUTH_USER_MODEL = 'accounts.User'

# Auth Cookies
AUTH_COOKIE = 'access'
AUTH_COOKIE_ACCESS_MAX_AGE = 60 * 60
AUTH_COOKIE_REFRESH_MAX_AGE = 60 * 60 * 24
AUTH_COOKIE_SECURE = False
AUTH_COOKIE_HTTP_ONLY = True
AUTH_COOKIE_PATH = '/'
AUTH_COOKIE_SAMESITE = 'Lax'

# Host for Backlinks
BACKEND_HOST = getenv('BACKEND_HOST')
# settings.py

JAZZMIN_SETTINGS = {
    "site_title": "EmpowerLawPH Admin",
    "site_header": "EmpowerLawPH",
    "site_brand": "EmpowerLawPH",
    "welcome_sign": "Welcome to EmpowerLawPH Admin",
    "site_logo": "img/empowerlawph-logo.png",  # optional: put your logo here
    "site_logo_classes": "img-circle",
    "copyright": "EmpowerLawPH © 2025",
    "user_avatar": "profile_image",  # if your user model uses this

    "topmenu_links": [
        {"name": "Dashboard", "url": "admin:index", "permissions": ["auth.view_user"]},
    ],

    "usermenu_links": [
        {"model": "auth.user"},
        {"name": "Support", "url": "https://empowerlawph.ph/contact", "new_window": True},
    ],

    "show_sidebar": True,
    "navigation_expanded": True,
    "hide_apps": [],
    "hide_models": [],

    "order_with_respect_to": [
        "auth", "users", "case", "contact", "highlight", "logs"
    ],

    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "auth.Group": "fas fa-users",

        "case.case": "fas fa-gavel text-success",
        "case.casesummary": "fas fa-align-left text-info",
        "case.casecitation": "fas fa-quote-right text-secondary",
        "case.externalprecedingcase": "fas fa-share-alt",
        "case.keyword": "fas fa-key",
        "case.practicearea": "fas fa-tags",
        "case.recentlyopenedcase": "fas fa-history",

        "contact.contactmessage": "fas fa-envelope text-warning",

        "highlight.highlight": "fas fa-highlighter text-danger",
        "logs.loginlog": "fas fa-sign-in-alt",
        "logs.searchlog": "fas fa-search",
        "rest_framework.authtoken": "fas fa-key",
    },

    "custom_css": "css/admin-custom.css",
    "primary_color": "#0070c0",
    "custom_js": None,
    "use_google_fonts_cdn": True,
    "show_ui_builder": False,


}

FRONTEND_DOMAIN=getenv('FRONTEND_DOMAIN','http://localhost:3000')
