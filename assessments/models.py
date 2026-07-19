# assessments/models.py

from django.db import models
from django.conf import settings
import json

class AssessmentSession(models.Model):
    """评估会话"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE, 
        related_name='assessment_sessions'
    )
    ai_prompt = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"


class AIQuestion(models.Model):
    """AI生成的问题"""
    session = models.ForeignKey(AssessmentSession, on_delete=models.CASCADE, related_name='questions')
    content = models.TextField(verbose_name='问题内容')
    order = models.IntegerField(verbose_name='问题顺序', default=0)
    is_active = models.BooleanField(default=True, verbose_name='是否有效')
    created_at = models.DateTimeField(auto_now_add=True)
    
    # 用于问题库的字段
    category = models.CharField(max_length=50, blank=True, null=True, 
                               choices=[
                                   ('学业负担', '学业负担'),
                                   ('考试压力', '考试压力'),
                                   ('时间管理', '时间管理'),
                                   ('家庭期望', '家庭期望'),
                                   ('未来规划', '未来规划'),
                                   ('人际关系', '人际关系'),
                                   ('自我认知', '自我认知'),
                               ], verbose_name='问题类别')
    usage_count = models.IntegerField(default=0, verbose_name='使用次数')
    effectiveness_score = models.FloatField(default=0.0, verbose_name='有效性评分')
    
    class Meta:
        ordering = ['order']
        indexes = [
            models.Index(fields=['category', '-usage_count']),
            models.Index(fields=['is_active']),
        ]
    
    def __str__(self):
        return f"{self.order}. {self.content[:50]}..."


class AIAnswer(models.Model):
    """用户对AI问题的回答"""
    question = models.ForeignKey(AIQuestion, on_delete=models.CASCADE, related_name='answers')
    answer_text = models.TextField(verbose_name='回答内容')
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"回答: {self.answer_text[:50]}..."


class AIEvaluation(models.Model):
    """AI评估结果"""
    session = models.ForeignKey(AssessmentSession, on_delete=models.CASCADE, related_name='evaluations')
    stress_score = models.IntegerField(verbose_name='压力分数')
    stress_level = models.CharField(max_length=10, verbose_name='压力级别',
                                   choices=[('低', '低'), ('中', '中'), ('高', '高')])
    ai_summary = models.TextField(verbose_name='AI分析总结')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.session.user.username} - {self.stress_level}压力 ({self.stress_score})"


class QuestionBank(models.Model):
    """
    问题库：存储所有AI生成的高质量问题，供后续复用
    """
    content = models.TextField(verbose_name='问题内容')
    category = models.CharField(max_length=50, blank=True, null=True, 
                               choices=[
                                   ('学业负担', '学业负担'),
                                   ('考试压力', '考试压力'),
                                   ('时间管理', '时间管理'),
                                   ('家庭期望', '家庭期望'),
                                   ('未来规划', '未来规划'),
                                   ('人际关系', '人际关系'),
                                   ('自我认知', '自我认知'),
                               ], verbose_name='问题类别')
    source = models.CharField(max_length=50, default='AI生成', verbose_name='问题来源')
    usage_count = models.IntegerField(default=0, verbose_name='使用次数')
    avg_score = models.FloatField(default=0.0, verbose_name='平均评分')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-usage_count', '-avg_score']
        indexes = [
            models.Index(fields=['category', '-usage_count']),
            models.Index(fields=['is_active']),
        ]
    
    def __str__(self):
        return f"{self.category} - {self.content[:50]}..."