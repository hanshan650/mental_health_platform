from django.contrib import admin
from .models import (
    ForumPost, ForumPostComment
)

# 论坛相关模型
@admin.register(ForumPost)
class ForumPostAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'category', 'anonymous', 'likes', 'created_at']
    list_filter = ['category', 'anonymous', 'created_at']
    search_fields = ['title', 'content', 'author__username']
    readonly_fields = ['created_at', 'updated_at']

@admin.register(ForumPostComment)
class ForumPostCommentAdmin(admin.ModelAdmin):
    list_display = ['post', 'author', 'created_at']
    list_filter = ['created_at']
    search_fields = ['content', 'author__username']

# # 治疗师相关模型
# @admin.register(Therapist)
# class TherapistAdmin(admin.ModelAdmin):
#     list_display = ['user', 'specialization', 'rating']
#     search_fields = ['user__username', 'specialization']

# @admin.register(Appointment)
# class AppointmentAdmin(admin.ModelAdmin):
#     list_display = ['therapist', 'client', 'appointment_time', 'status']
#     list_filter = ['status', 'appointment_time']
#     search_fields = ['therapist__user__username', 'client__username']

# @admin.register(LiveQA)
# class LiveQAAdmin(admin.ModelAdmin):
#     list_display = ['title', 'expert', 'scheduled_time', 'created_at']
#     list_filter = ['scheduled_time', 'created_at']
#     search_fields = ['title', 'description']

# # 支持小组相关模型
# @admin.register(SupportGroup)
# class SupportGroupAdmin(admin.ModelAdmin):
#     list_display = ['name', 'category', 'is_private', 'created_by', 'get_member_count', 'is_active', 'created_at']
#     list_filter = ['category', 'is_private', 'is_active', 'created_at']
#     search_fields = ['name', 'description', 'created_by__username']
#     readonly_fields = ['created_at', 'updated_at']
    
#     def get_member_count(self, obj):
#         return obj.get_member_count()
#     get_member_count.short_description = '成员数'

# @admin.register(GroupMember)
# class GroupMemberAdmin(admin.ModelAdmin):
#     list_display = ['group', 'user', 'role', 'is_active', 'joined_at']
#     list_filter = ['role', 'is_active', 'joined_at']
#     search_fields = ['group__name', 'user__username']

# @admin.register(GroupPost)
# class GroupPostAdmin(admin.ModelAdmin):
#     list_display = ['title', 'group', 'author', 'is_anonymous', 'is_pinned', 'likes', 'created_at']
#     list_filter = ['is_anonymous', 'is_pinned', 'created_at']
#     search_fields = ['title', 'content', 'author__username', 'group__name']
#     readonly_fields = ['created_at', 'updated_at']

# @admin.register(GroupPostComment)
# class GroupPostCommentAdmin(admin.ModelAdmin):
#     list_display = ['post', 'author', 'is_anonymous', 'created_at']
#     list_filter = ['is_anonymous', 'created_at']
#     search_fields = ['content', 'author__username', 'post__title']
