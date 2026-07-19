from django.shortcuts import render


def breathing_room(request):
    """盒式呼吸引导页（无数据库，纯前端动效）。"""
    return render(request, "wellness/breathing.html")
