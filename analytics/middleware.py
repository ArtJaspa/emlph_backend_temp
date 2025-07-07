
from django.utils.timezone import now
from .models import ApiLog

class ApiUsageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if request.path.startswith('/api/'):
            ApiLog.objects.create(
                path=request.path,
                method=request.method,
                timestamp=now(),
                ip=request.META.get('REMOTE_ADDR', '')
            )

        return response
