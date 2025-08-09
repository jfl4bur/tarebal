"""
Middleware personalizado para debug de autenticación.
"""

import logging

logger = logging.getLogger(__name__)


class AuthDebugMiddleware:
    """
    Middleware para debuggear problemas de autenticación.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Log de información de autenticación
        if request.path.startswith('/api/'):
            logger.info(f"API Request: {request.method} {request.path}")
            logger.info(f"User: {request.user}")
            logger.info(f"Authenticated: {request.user.is_authenticated}")
            if hasattr(request, 'auth'):
                logger.info(f"Auth: {request.auth}")
        
        response = self.get_response(request)
        
        # Log de respuesta
        if request.path.startswith('/api/'):
            logger.info(f"API Response: {response.status_code}")
        
        return response


class CSRFExemptMiddleware:
    """
    Middleware para eximir las APIs del CSRF.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Eximir APIs del CSRF
        if request.path.startswith('/api/'):
            setattr(request, '_dont_enforce_csrf_checks', True)
        
        response = self.get_response(request)
        return response 