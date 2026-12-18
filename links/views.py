from django.shortcuts import render
from .models import FriendlyLink


def links_view(request):
    links = FriendlyLink.objects.filter(is_active=True)
    return render(request, 'pages/links.html', {'links': links})
