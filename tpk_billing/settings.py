from pathlib import Path
import os
from decouple import Csv, config

BASE_DIR = Path(__file__).resolve().parent.parent

DEFAULT_SECRET_KEY = 'django-insecure-change-this-in-production-key-for-tpk-billing'
SECRET_KEY = config(
    'SECRET_KEY',
    default=DEFAULT_SECRET_KEY,
)

DEBUG = config('DEBUG', default=True, cast=bool)

ALLOWED_HOSTS = config(
    'ALLOWED_HOSTS',
    default='127.0.0.1,localhost',
    cast=Csv(),
)
CSRF_TRUSTED_ORIGINS = config(
    'CSRF_TRUSTED_ORIGINS',
    default='',
    cast=Csv(),
)

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'crispy_forms',
    'crispy_bootstrap5',
    'billing',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'tpk_billing.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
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

WSGI_APPLICATION = 'tpk_billing.wsgi.application'

DATABASE_ENGINE = config('DATABASE_ENGINE', default='sqlite').lower()
if DATABASE_ENGINE == 'postgresql':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': config('DB_NAME'),
            'USER': config('DB_USER'),
            'PASSWORD': config('DB_PASSWORD'),
            'HOST': config('DB_HOST', default='localhost'),
            'PORT': config('DB_PORT', default='5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': config('SQLITE_PATH', default=BASE_DIR / 'db.sqlite3'),
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Asia/Kolkata'

USE_I18N = True

USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

COMPANY_NAME = config('COMPANY_NAME', default='Thaatha Petti Kadai')
COMPANY_ADDRESS = config('COMPANY_ADDRESS', default='')
COMPANY_PHONE = config('COMPANY_PHONE', default='9840265829')
COMPANY_EMAIL = config('COMPANY_EMAIL', default='')
COMPANY_WEBSITE = config('COMPANY_WEBSITE', default='www.thaathapettikadai.com')
COMPANY_GSTIN = config('COMPANY_GSTIN', default='')
COMPANY_STATE_NAME = config('COMPANY_STATE_NAME', default='')
COMPANY_STATE_CODE = config('COMPANY_STATE_CODE', default='')
COMPANY_PAN = config('COMPANY_PAN', default='')
COMPANY_BANK_NAME = config('COMPANY_BANK_NAME', default='')
COMPANY_BANK_ACCOUNT = config('COMPANY_BANK_ACCOUNT', default='')
COMPANY_BANK_BRANCH_IFSC = config('COMPANY_BANK_BRANCH_IFSC', default='')
PUSH_VAPID_PUBLIC_KEY = config('PUSH_VAPID_PUBLIC_KEY', default='')
PUSH_VAPID_PRIVATE_KEY = config('PUSH_VAPID_PRIVATE_KEY', default='')
PUSH_VAPID_SUBJECT = config('PUSH_VAPID_SUBJECT', default='mailto:admin@example.com')

# Google Drive backups (service account JSON key + optional shared folder)
GDRIVE_CREDENTIALS_FILE = config('GDRIVE_CREDENTIALS_FILE', default='')
GDRIVE_FOLDER_ID = config('GDRIVE_FOLDER_ID', default='')

# E-mail delivery of the monthly sales package (invoices + Excel as ZIP)
EMAIL_HOST = config('EMAIL_HOST', default='smtp.gmail.com')
EMAIL_PORT = config('EMAIL_PORT', default=587, cast=int)
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
EMAIL_USE_TLS = config('EMAIL_USE_TLS', default=True, cast=bool)
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER or 'noreply@example.com'
SALES_REPORT_EMAIL = config('SALES_REPORT_EMAIL', default='')

if not DEBUG:
    if SECRET_KEY == DEFAULT_SECRET_KEY:
        raise RuntimeError('Set SECRET_KEY in the environment before using production mode.')
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'

CRISPY_ALLOWED_TEMPLATE_PACKS = "bootstrap5"
CRISPY_TEMPLATE_PACK = "bootstrap5"

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'login'
