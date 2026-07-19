# mental_health_platform/asgi.py

import os
from django.core.asgi import get_asgi_application

# 确保这里的环境变量设置正确
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mental_health_platform.settings')

# 先初始化 Django
django_asgi_app = get_asgi_application()

# 然后导入 channels 相关
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack
from channels.security.websocket import AllowedHostsOriginValidator

# 延迟导入 routing
from counseling.routing import websocket_urlpatterns

application = ProtocolTypeRouter({
    'http': django_asgi_app,
    'websocket': AllowedHostsOriginValidator(
        AuthMiddlewareStack(
            URLRouter(
                websocket_urlpatterns
            )
        )
    ),
})