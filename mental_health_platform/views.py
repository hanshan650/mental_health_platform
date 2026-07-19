from site_analytics.models import DailyVisit
from datetime import date
from django.shortcuts import render

def index(request):
    today = date.today()

    obj, created = DailyVisit.objects.get_or_create(date=today)
    if not created:
        obj.count += 1
        obj.save()

    return render(request, 'index.html')
