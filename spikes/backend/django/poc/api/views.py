from django.contrib.auth.hashers import make_password, check_password
from django.core import signing
from django.http import JsonResponse, HttpRequest
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt
import json
import requests

@require_GET
def fetch(request):
    res = requests.get('https://api.github.com/events').json()

    return JsonResponse({"response": res})

USERS = {
    "antoine": "12345",
    "daniel": "oui",
    "jeanpierre": "test",
}

@csrf_exempt
@require_POST
def login(request: HttpRequest):
    body = json.loads(request.body)
    username = body.get("username")

    if username in USERS:
        password = make_password(USERS[username])
        if check_password(body.get("password"), password):
            token = signing.dumps(username)
            return JsonResponse({"access_token": token, "token_type": "bearer"})
    return JsonResponse({"error": "invalid credentials"}, status=401)

# Protected route: expects "Authorization: Bearer <token>"
@require_GET
def me(request: HttpRequest):
    token = request.headers.get("Authorization", "").removeprefix("Bearer ")

    try:
        username = signing.loads(token, max_age=3600)
    except signing.BadSignature:
        return JsonResponse({"error": "invalid token"}, status=401)
    return JsonResponse({"username": username})

@require_GET
def health(request):
    return JsonResponse({"status": "ok"})