from django.db import models
from django.conf import settings
from django.utils import timezone

class ChatSession(models.Model):
    """聊天会话"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='chat_sessions')
    title = models.CharField(max_length=200, blank=True, default='新对话')
    
    # 会话状态
    is_active = models.BooleanField(default=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    
    # 情绪分析
    dominant_emotion = models.CharField(max_length=50, blank=True)
    emotion_summary = models.JSONField(default=dict, blank=True)
    
    # 统计
    message_count = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-updated_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"
    
    def end_session(self):
        self.is_active = False
        self.ended_at = timezone.now()
        self.save()


class ChatMessage(models.Model):
    """聊天消息"""
    SENDER_CHOICES = [
        ('user', '用户'),
        ('bot', 'AI树洞'),
    ]
    
    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name='messages')
    sender = models.CharField(max_length=10, choices=SENDER_CHOICES)
    content = models.TextField()
    
    # 情绪分析（对用户消息）
    emotion_score = models.FloatField(null=True, blank=True)
    emotion_label = models.CharField(max_length=50, blank=True)
    keywords = models.JSONField(default=list, blank=True)
    
    # 风险检测
    has_danger_words = models.BooleanField(default=False)
    danger_words = models.JSONField(default=list, blank=True)
    risk_level = models.CharField(max_length=10, blank=True)  # 低、中、高
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['created_at']
    
    def __str__(self):
        return f"{self.get_sender_display()}: {self.content[:50]}..."


class MoodDiary(models.Model):
    """心情日记（独立功能）"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='mood_diaries')
    content = models.TextField(verbose_name='日记内容')
    
    # 情绪标签
    mood = models.CharField(max_length=20, verbose_name='心情', choices=[
        ('happy', '开心'), ('calm', '平静'), ('anxious', '焦虑'),
        ('sad', '悲伤'), ('angry', '愤怒'), ('tired', '疲惫'),
    ])
    
    # 情绪分析
    emotion_score = models.FloatField(default=0.5)
    keywords = models.JSONField(default=list)

    # 新增：照片相关字段
    photo = models.ImageField(upload_to='diary_photos/', blank=True, null=True, verbose_name='配图')
    photo_emotion = models.CharField(max_length=50, blank=True, verbose_name='照片识别情绪')
    photo_emotion_score = models.FloatField(default=0, verbose_name='照片情绪分')
    
    # 隐私设置
    is_public = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.created_at.date()}"