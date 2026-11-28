"""Cloud configuration; the original development settings remain unchanged."""
from .settings import *
from django.core.exceptions import ImproperlyConfigured

DEBUG = False
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    raise ImproperlyConfigured('DJANGO_SECRET_KEY is required.')

ALLOWED_HOSTS = [value.strip() for value in os.environ.get(
    'DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,healthcheck.railway.app'
).split(',') if value.strip()]
for name in ('RAILWAY_PUBLIC_DOMAIN', 'RAILWAY_PRIVATE_DOMAIN'):
    if os.environ.get(name):
        ALLOWED_HOSTS.append(os.environ[name])
CSRF_TRUSTED_ORIGINS = [value.strip() for value in os.environ.get(
    'DJANGO_CSRF_TRUSTED_ORIGINS', ''
).split(',') if value.strip()]

def required(name):
    value = os.environ.get(name)
    if not value:
        raise ImproperlyConfigured(f'{name} is required.')
    return value

DATABASES = {'default': {
    'ENGINE': 'django.db.backends.mysql',
    'NAME': required('MYSQLDATABASE'),
    'USER': required('MYSQLUSER'),
    'PASSWORD': required('MYSQLPASSWORD'),
    'HOST': required('MYSQLHOST'),
    'PORT': os.environ.get('MYSQLPORT', '3306'),
    'CONN_MAX_AGE': 60,
    'CONN_HEALTH_CHECKS': True,
    'OPTIONS': {'charset': 'utf8mb4', 'init_command': "SET sql_mode='STRICT_TRANS_TABLES'"},
}}
if os.environ.get('MYSQL_SSL_CA'):
    DATABASES['default']['OPTIONS']['ssl'] = {'ca': os.environ['MYSQL_SSL_CA']}

MIDDLEWARE = list(MIDDLEWARE)
MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'},
}
ROOT_URLCONF = 'CommuteX.production_urls'
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = True
SECURE_REDIRECT_EXEMPT = [r'^health/$']
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

LOGGING = {
    'version': 1, 'disable_existing_loggers': False,
    'handlers': {'console': {'class': 'logging.StreamHandler'}},
    'root': {'handlers': ['console'], 'level': 'INFO'},
}
