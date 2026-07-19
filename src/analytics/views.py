from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone

from .services import EmotionHeatmapService, WeeklyReportService
from .models import WeeklyReport

@login_required
def heatmap_view(request):
    """情绪热力图页面 - 近30天"""
    return render(request, 'analytics/heatmap.html')

@login_required
def get_heatmap_data(request):
    """获取近30天热力图数据API"""
    days = int(request.GET.get('days', 30))
    data = EmotionHeatmapService.generate_heatmap_data(request.user, days)
    return JsonResponse(data)

@login_required
def weekly_report_view(request):
    """情绪周报页面"""
    # 获取最近的周报
    reports = WeeklyReportService.get_recent_reports(request.user)
    
    # 获取当前周报（本周）
    current_report = WeeklyReportService.generate_report(request.user)
    
    context = {
        'reports': reports,
        'current_report': current_report
    }
    return render(request, 'analytics/weekly_report.html', context)

@login_required
def get_report_detail(request, report_id):
    """获取周报详情API"""
    report = WeeklyReport.objects.get(id=report_id, user=request.user)
    data = {
        'id': report.id,
        'start_date': report.start_date.strftime('%Y-%m-%d'),
        'end_date': report.end_date.strftime('%Y-%m-%d'),
        'avg_score': report.avg_emotion_score,
        'max_score': report.max_emotion_score,
        'min_score': report.min_emotion_score,
        'volatility': report.emotion_volatility,
        'summary': report.summary,
        'suggestion': report.suggestion,
        'total_records': report.total_records,
        'assessment_count': report.assessment_count,
        'chat_count': report.chat_count,
        'top_keywords': report.top_keywords,
        'emotion_distribution': report.emotion_distribution,
    }
    return JsonResponse(data)