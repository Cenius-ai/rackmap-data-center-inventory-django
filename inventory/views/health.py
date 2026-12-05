from django.http import HttpResponse


def health(request):
    """Cheap liveness probe; the dashboard at / is the real front door."""
    return HttpResponse("ok", content_type="text/plain")
