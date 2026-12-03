import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pcshop.settings")
from django.core.asgi import get_asgi_application

application = get_asgi_application()
