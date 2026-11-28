from django.http import JsonResponse
from django.urls import path
from .urls import urlpatterns as app_patterns

def health(request):
    return JsonResponse({'status': 'ok'})

urlpatterns = [path('health/', health)] + app_patterns
