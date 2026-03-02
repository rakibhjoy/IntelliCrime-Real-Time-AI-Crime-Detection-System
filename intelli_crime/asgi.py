"""
ASGI config for IntelliCrime project.
"""
import os
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'intelli_crime.settings')

application = ProtocolTypeRouter({
    "http": get_asgi_application(),
})
