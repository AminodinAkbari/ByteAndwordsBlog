"""
CORS origins for local development plus ContentSecurityPolicyMiddleware for avoiding inline scripts.

For production we must restrict Access-Control-Allow-Origin to our real domain, or better yet, use django-cors-headers because it validates origins, supports caching, and is bulletproof.
"""
from django.http import HttpResponse

# TODO: Check if this CORS policy not standard and we should do some changes on it. For now , it's fit for local development.
# This middleware uses in MIDDLEWARE in settings.py file.

class LocalCorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Handle CORS preflight (OPTIONS) directly
        if request.method == "OPTIONS":
            response = HttpResponse(status=200)
        else:
            response = self.get_response(request)

        # Add CORS headers to every response
        response["Access-Control-Allow-Origin"] = "http://localhost:5173"
        response["Access-Control-Allow-Credentials"] = "true"
        response["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
        response["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Visitor-Id"
        return response
    

class ContentSecurityPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        # Basic policy for a DRF API consumed by a React SPA
        policy = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data: http://127.0.0.1:8001 https://yourdomain.com; "  # place holder for production domain
            "connect-src 'self' http://127.0.0.1:8001 https://yourdomain.com; "    # Allow API calls
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self';"
        )
        response['Content-Security-Policy'] = policy
        return response