from django import forms
from .models import ForumPost, ForumPostComment, GroupPostComment, SupportGroup, GroupPost


class ForumPostForm(forms.ModelForm):
    class Meta:
        model = ForumPost
        fields = ['category', 'title', 'content', 'anonymous']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '请输入标题'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 6, 'placeholder': '请输入详细内容'}),
            'anonymous': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'category': '问题分类',
            'title': '标题',
            'content': '内容',
            'anonymous': '匿名？',
        }


class ForumPostCommentForm(forms.ModelForm):
    class Meta:
        model = ForumPostComment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': '请输入评论...'
            }),
        }


class SupportGroupForm(forms.ModelForm):
    """创建/编辑小组的表单"""
    class Meta:
        model = SupportGroup
        fields = ['name', 'description', 'category', 'visibility', 'requires_approval', 
                 'max_members', 'tags', 'avatar', 'cover_image']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'tags': forms.TextInput(attrs={'placeholder': '例如: 考研,压力,焦虑'}),
        }


class GroupPostForm(forms.ModelForm):
    """小组帖子表单"""
    class Meta:
        model = GroupPost
        fields = ['title', 'content', 'post_type', 'attachments']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 5}),
        }

class GroupPostCommentForm(forms.ModelForm):
    """帖子评论表单"""
    class Meta:
        model = GroupPostComment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'rows': 3, 
                'placeholder': '写下你的评论...',
                'class': 'form-control'
            }),
        }
        labels = {
            'content': ''
        }