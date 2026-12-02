"""Middlewares de sécurité et d'en-têtes HTTP pour JUST SECUR."""


class SecurityHeadersMiddleware:
    """Applique une Content-Security-Policy sobre et les en-têtes complémentaires."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        # CSP adaptée : autorise les polices Google Fonts, les cartes OpenStreetMap/Google Maps en iframe
        # et les scripts/styles locaux sans ressources externes non maîtrisées.
        if "Content-Security-Policy" not in response:
            csp = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline'; "
                "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                "font-src 'self' https://fonts.gstatic.com data:; "
                "img-src 'self' data: blob: https://res.cloudinary.com https://*.tile.openstreetmap.org; "
                "frame-src 'self' https://www.openstreetmap.org https://www.google.com https://maps.google.com; "
                "connect-src 'self'; "
                "object-src 'none'; "
                "base-uri 'self'; "
                "frame-ancestors 'none';"
            )
            response["Content-Security-Policy"] = csp
        response.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        return response
