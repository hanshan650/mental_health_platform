from django.db import models
from django.conf import settings
from django.utils import timezone

class WeeklyReport(models.Model):
    """情绪周报"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='weekly_reports')
    
    # 时间范围
    start_date = models.DateField(verbose_name='开始日期')
    end_date = models.DateField(verbose_name='结束日期')
    week_number = models.IntegerField(verbose_name='年第几周')
    
    # 统计数据
    avg_emotion_score = models.FloatField(verbose_name='平均情绪分')
    max_emotion_score = models.FloatField(verbose_name='最高情绪分')
    min_emotion_score = models.FloatField(verbose_name='最低情绪分')
    emotion_volatility = models.FloatField(verbose_name='情绪波动性', default=0)
    
    # 情绪分布
    emotion_distribution = models.JSONField(verbose_name='情绪分布', default=dict)
    
    # 关键词云
    top_keywords = models.JSONField(verbose_name='关键词TOP10', default=list)
    
    # 统计
    total_records = models.IntegerField(verbose_name='记录总数', default=0)
    assessment_count = models.IntegerField(verbose_name='评估次数', default=0)
    chat_count = models.IntegerField(verbose_name='聊天次数', default=0)
    
    # AI生成内容
    summary = models.TextField(verbose_name='周报总结', blank=True)
    suggestion = models.TextField(verbose_name='下周建议', blank=True)
    
    # 是否已发送
    is_sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-end_date']
        unique_together = ['user', 'week_number', 'start_date']  # 一周一份报告
    
    def __str__(self):
        return f"{self.user.username} - {self.start_date} 至 {self.end_date}"


class EmotionHeatmap(models.Model):
    """情绪热力图数据"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='heatmap_data')
    
    # 日期
    date = models.DateField(verbose_name='日期', db_index=True)
    
    # 情绪数据
    avg_score = models.FloatField(verbose_name='平均情绪分')
    record_count = models.IntegerField(verbose_name='记录数量', default=0)
    
    # 情绪标签（当天最主要的情绪）
    dominant_emotion = models.CharField(max_length=20, verbose_name='主导情绪', blank=True)
    
    # 是否有危险词
    has_danger = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-date']
        unique_together = ['user', 'date']  # 一天一条记录
    
    def __str__(self):
        return f"{self.user.username} - {self.date} - {self.avg_score}"