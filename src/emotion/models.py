# emotion/models.py
from django.db import models
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

class EmotionRecord(models.Model):
    """情绪记录"""
    EMOTION_CHOICES = [
        ('positive', '积极'),
        ('neutral', '中性'),
        ('negative', '消极'),
        ('anxiety', '焦虑'),
        ('depression', '抑郁'),
        ('anger', '愤怒'),
        ('fear', '恐惧'),
        ('joy', '快乐'),
        ('sadness', '悲伤'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='emotion_records')
    
    # 通用关联
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    content_object = GenericForeignKey('content_type', 'object_id')
    
    # 情绪数据
    emotion_type = models.CharField(max_length=20, choices=EMOTION_CHOICES, verbose_name='情绪类型', db_index=True)
    emotion_score = models.FloatField(verbose_name='情绪得分', help_text='0-1之间，越高越积极')
    
    # 详细分析
    sentiment_score = models.FloatField(verbose_name='情感得分', default=0.5)
    confidence = models.FloatField(verbose_name='置信度', default=0.8)
    
    # 情绪细分
    emotions_detail = models.JSONField(verbose_name='情绪详情', default=dict, blank=True)
    
    # 关键词
    keywords = models.JSONField(verbose_name='关键词', default=list, blank=True)
    
    # 来源
    source_text = models.TextField(verbose_name='源文本', blank=True)
    source_type = models.CharField(max_length=50, verbose_name='来源类型', db_index=True,
                                   choices=[
                                       ('assessment', '问卷回答'),
                                       ('post', '社区帖子'),
                                       ('comment', '社区评论'),
                                       ('diary', '心情日记'),
                                   ], default='assessment')
    source_id = models.CharField(max_length=100, verbose_name='来源ID', blank=True, db_index=True)
    
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['user', 'emotion_type']),
        ]
        verbose_name = '情绪记录'
        verbose_name_plural = '情绪记录'
    
    def __str__(self):
        return f"{self.user.username} - {self.get_emotion_type_display()} - {self.created_at.date()}"


class EmotionStats(models.Model):
    """情绪统计"""
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='emotion_stats')
    
    # 总体统计
    avg_score_7d = models.FloatField(verbose_name='7天平均分', default=0.5)
    avg_score_30d = models.FloatField(verbose_name='30天平均分', default=0.5)
    avg_score_90d = models.FloatField(verbose_name='90天平均分', default=0.5)
    
    # 趋势
    trend_7d = models.CharField(max_length=10, verbose_name='7天趋势', default='平稳')
    trend_30d = models.CharField(max_length=10, verbose_name='30天趋势', default='平稳')
    volatility = models.FloatField(verbose_name='情绪波动性', default=0)
    
    # 主导情绪
    dominant_emotion = models.CharField(max_length=20, verbose_name='主导情绪', default='中性')
    
    # 情绪分布
    emotion_distribution = models.JSONField(verbose_name='情绪分布', default=dict)
    
    # 需要关注的指标（用情绪分数替代危险词）
    low_score_count_30d = models.IntegerField(verbose_name='30天内低分次数', default=0)
    
    # 记录总数
    total_records = models.IntegerField(verbose_name='总记录数', default=0)
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = '情绪统计'
        verbose_name_plural = '情绪统计'
    
    def __str__(self):
        return f"{self.user.username} - 情绪统计"