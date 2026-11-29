from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST


@require_GET
def fetch(request):
    return JsonResponse({"status": "not dev yet"})

@require_POST
def login(request):
    return JsonResponse({"status": "not dev yet"})

@require_GET
def health(request):
    return JsonResponse({"status": "ok"})