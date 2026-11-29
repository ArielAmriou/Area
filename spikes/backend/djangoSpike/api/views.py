from django.contrib.auth.hashers import make_password, check_password
from django.http import JsonResponse, HttpRequest
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt
import json
import requests

@require_GET
def fetch(request):
    res = requests.get('https://api.github.com/events').json()

    return JsonResponse({"response": res})

@csrf_exempt
@require_POST
def login(request: HttpRequest):
    password = make_password("12345")

    if check_password(json.loads(request.body), password) :
        return JsonResponse({"status": "logged in"})
    return JsonResponse({"status": "wrong password"}, status=401)

@require_GET
def health(request):
    return JsonResponse({"status": "ok"})