import os
import sys
from pathlib import Path


PROJECT_ROOT = Path('/home/YOUR_USERNAME/tpk-billing-software')

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tpk_billing.settings')
os.environ.setdefault('DEBUG', 'False')
os.environ.setdefault('ALLOWED_HOSTS', 'YOUR_USERNAME.pythonanywhere.com')
os.environ.setdefault(
    'CSRF_TRUSTED_ORIGINS',
    'https://YOUR_USERNAME.pythonanywhere.com',
)

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
