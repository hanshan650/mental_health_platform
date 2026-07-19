from django.http import JsonResponse
from datetime import date, timedelta
from .models import DailyVisit

def weekly_visits(request):
    today = date.today()
    start_day = today - timedelta(days=6)

    records = DailyVisit.objects.filter(
        date__range=[start_day, today]
    ).order_by('date')

    dates = []
    counts = []

    for r in records:
        dates.append(r.date.strftime('%m-%d'))
        counts.append(r.count)

    return JsonResponse({
        'dates': dates,
        'counts': counts
    })
