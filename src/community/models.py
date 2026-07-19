from django.db import models
from django.conf import settings
from django.utils import timezone


class ForumPost(models.Model):
    CATEGORY_CHOICES = [
        ('anxiety', '焦虑'),
        ('depression', '抑郁'),
        ('stress', '压力'),
        ('other', '其他'),
    ]
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)  # 匿名可为空
    title = models.CharField(max_length=200)
    content = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    likes = models.PositiveIntegerField(default=0)
    anonymous = models.BooleanField(default=False)

    def display_author(self):
        return "匿名用户" if self.anonymous else self.author.username

    def __str__(self):
        return self.title

    def is_valid(self):
        pass



class ForumPostComment(models.Model):
    post = models.ForeignKey(ForumPost, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

# community/models.py

# ==================== 小组功能模型 ====================

class SupportGroup(models.Model):
    """支持小组"""
    CATEGORY_CHOICES = [
        ('考试焦虑', '考试焦虑'),
        ('抑郁情绪', '抑郁情绪'),
        ('人际关系', '人际关系'),
        ('家庭问题', '家庭问题'),
        ('自我成长', '自我成长'),
        ('学业压力', '学业压力'),
        ('就业迷茫', '就业迷茫'),
    ]
    
    VISIBILITY_CHOICES = [
        ('public', '公开'),
        ('private', '私密'),
        ('protected', '需审核'),
    ]
    
    # 基本信息
    name = models.CharField(max_length=100, verbose_name='小组名称')
    description = models.TextField(verbose_name='小组描述')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, verbose_name='分类')
    
    # 创建者和管理员
    creator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
                               related_name='created_groups', verbose_name='创建者')
    admins = models.ManyToManyField(settings.AUTH_USER_MODEL, related_name='admin_groups', 
                                    blank=True, verbose_name='管理员')
    
    # 成员相关 - 关键修改在这里
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL, 
        through='GroupMembership',
        through_fields=('group', 'user'),  # 指定中间表的字段顺序
        related_name='joined_groups', 
        verbose_name='成员'
    )
    
    max_members = models.IntegerField(default=50, verbose_name='最大成员数')
    
    # 隐私设置
    visibility = models.CharField(max_length=10, choices=VISIBILITY_CHOICES, 
                                 default='public', verbose_name='可见性')
    requires_approval = models.BooleanField(default=False, verbose_name='需要审核')
    
    # 统计信息
    member_count = models.IntegerField(default=0, verbose_name='成员数')
    post_count = models.IntegerField(default=0, verbose_name='帖子数')
    
    # 小组头像和背景
    avatar = models.ImageField(upload_to='group_avatars/', blank=True, null=True)
    cover_image = models.ImageField(upload_to='group_covers/', blank=True, null=True)
    
    # 标签（用于搜索）
    tags = models.CharField(max_length=200, blank=True, help_text='用逗号分隔')
    
    # 时间信息
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-post_count', '-member_count']
        indexes = [
            models.Index(fields=['category', '-created_at']),
            models.Index(fields=['visibility']),
        ]
        verbose_name = '支持小组'
        verbose_name_plural = '支持小组'
    
    def __str__(self):
        return self.name
    
    def update_member_count(self):
        self.member_count = self.members.count()
        self.save(update_fields=['member_count'])
    
    def update_post_count(self):
        self.post_count = self.posts.count()
        self.save(update_fields=['post_count'])


class GroupMembership(models.Model):
    """小组成员关系"""
    ROLE_CHOICES = [
        ('member', '成员'),
        ('admin', '管理员'),
        ('creator', '创建者'),
    ]
    
    STATUS_CHOICES = [
        ('pending', '待审核'),
        ('approved', '已加入'),
        ('rejected', '已拒绝'),
        ('banned', '已禁言'),
    ]
    
    # 这两个字段的顺序很重要，需要与 through_fields 保持一致
    group = models.ForeignKey(SupportGroup, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='member')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='approved')
    
    # 加入信息 - 简化版，移除 invited_by 避免歧义
    joined_at = models.DateTimeField(default=timezone.now)
    
    # 禁言信息
    banned_until = models.DateTimeField(null=True, blank=True)
    ban_reason = models.CharField(max_length=200, blank=True)
    
    # 最后活跃时间
    last_active = models.DateTimeField(default=timezone.now)
    
    class Meta:
        unique_together = ['user', 'group']  # 确保每个用户在每组中只有一条记录
        ordering = ['-joined_at']
        verbose_name = '小组成员'
        verbose_name_plural = '小组成员'
    
    def __str__(self):
        return f"{self.user.username} - {self.group.name}"


class GroupPost(models.Model):
    """小组帖子"""
    POST_TYPE = [
        ('normal', '普通'),
        ('announcement', '公告'),
        ('resource', '资源分享'),
        ('question', '提问求助'),
        ('experience', '经验分享'),
    ]
    
    group = models.ForeignKey(SupportGroup, on_delete=models.CASCADE, related_name='posts')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    
    title = models.CharField(max_length=200)
    content = models.TextField()
    post_type = models.CharField(max_length=20, choices=POST_TYPE, default='normal')
    
    # 置顶和精华
    is_pinned = models.BooleanField(default=False)
    is_essence = models.BooleanField(default=False)
    
    # 统计
    view_count = models.IntegerField(default=0)
    like_count = models.IntegerField(default=0)
    comment_count = models.IntegerField(default=0)
    
    # 附件（如资源文件）
    attachments = models.FileField(upload_to='group_attachments/', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_pinned', '-created_at']
        indexes = [
            models.Index(fields=['group', '-created_at']),
            models.Index(fields=['author', '-created_at']),
        ]
        verbose_name = '小组帖子'
        verbose_name_plural = '小组帖子'
    
    def __str__(self):
        return f"{self.group.name} - {self.title}"

# community/models.py

class GroupPost(models.Model):
    """小组帖子"""
    POST_TYPE = [
        ('normal', '普通'),
        ('announcement', '公告'),
        ('resource', '资源分享'),
        ('question', '提问求助'),
        ('experience', '经验分享'),
    ]
    
    group = models.ForeignKey(SupportGroup, on_delete=models.CASCADE, related_name='posts')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    
    title = models.CharField(max_length=200)
    content = models.TextField()
    post_type = models.CharField(max_length=20, choices=POST_TYPE, default='normal')
    
    # 置顶和精华
    is_pinned = models.BooleanField(default=False)
    is_essence = models.BooleanField(default=False)
    
    # 统计
    view_count = models.IntegerField(default=0)
    like_count = models.IntegerField(default=0)
    comment_count = models.IntegerField(default=0)
    
    # 附件
    attachments = models.FileField(upload_to='group_attachments/', blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_pinned', '-created_at']
        indexes = [
            models.Index(fields=['group', '-created_at']),
            models.Index(fields=['author', '-created_at']),
        ]
    
    def __str__(self):
        return f"{self.group.name} - {self.title}"


class GroupPostLike(models.Model):
    """帖子点赞"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    post = models.ForeignKey(GroupPost, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'post']  # 一个用户只能点赞一次
        
    def __str__(self):
        return f"{self.user.username} 点赞了 {self.post.title}"


class GroupPostComment(models.Model):
    """帖子评论"""
    post = models.ForeignKey(GroupPost, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    content = models.TextField(verbose_name='评论内容')
    
    # 回复功能（可选）
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['created_at']
        
    def __str__(self):
        return f"{self.author.username} 评论了 {self.post.title}"