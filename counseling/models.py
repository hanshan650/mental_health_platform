# counseling/models.py

from django.db import models
from django.conf import settings
from django.utils import timezone
import uuid

class CounselingRoom(models.Model):
    """咨询室"""
    ROLE_CHOICES = [
        ('counselor', '辅导员'),
        ('student', '学生'),
    ]
    STATUS_CHOICES = [
        ('waiting', '等待中'),
        ('active', '进行中'),
        ('ended', '已结束'),
    ]
    
    # 房间信息
    room_code = models.CharField(max_length=10, unique=True, default=uuid.uuid4().hex[:8].upper())
    
    # 参与者
    counselor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='counselor_rooms')
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='student_rooms')
    
    # 咨询信息
    topic = models.CharField(max_length=200, blank=True)
    scheduled_time = models.DateTimeField(null=True, blank=True)
    
    # 状态
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='waiting')
    
    # 时间记录
    start_time = models.DateTimeField(null=True, blank=True)
    end_time = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.room_code} - {self.counselor.username} ↔ {self.student.username}"


class CounselingMessage(models.Model):
    """咨询消息"""
    room = models.ForeignKey(CounselingRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']


class ConsultationEmotionRecord(models.Model):
    """咨询过程中的情绪记录"""
    room = models.ForeignKey(CounselingRoom, on_delete=models.CASCADE, related_name='emotion_records')
    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    
    emotion_type = models.CharField(max_length=50)  # happy, sad, angry, fear, neutral
    emotion_score = models.FloatField()  # 0-1
    confidence = models.FloatField()
    
    screenshot = models.ImageField(upload_to='counseling_screenshots/', blank=True, null=True)
    
    recorded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['recorded_at']


class CounselingReport(models.Model):
    """咨询报告"""
    room = models.OneToOneField(CounselingRoom, on_delete=models.CASCADE, related_name='report')
    
    # 咨询总结
    summary = models.TextField(blank=True)
    main_issues = models.JSONField(default=list, blank=True)
    
    # 情绪分析
    emotion_trend = models.JSONField(default=list, blank=True)
    avg_emotion_score = models.FloatField(default=0)
    
    # 建议
    suggestions = models.TextField(blank=True)
    
    # 后续计划
    follow_up_needed = models.BooleanField(default=False)
    follow_up_date = models.DateField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"报告 - {self.room.room_code}"