from django.urls import path
from . import views

app_name = 'community'

urlpatterns = [
    path('', views.community_home, name='community_home'),
    path('forums/', views.forum_list, name='forum_list'),
    path('forums/post/create/', views.create_post, name='create_post'),
    path('forums/post/<int:post_id>/', views.post_detail, name='post_detail'),
    path('forum/post/<int:post_id>/comment/', views.add_forum_comment, name='add_forum_comment'),

    path('post/<int:post_id>/edit/', views.edit_post, name='edit_post'),
    path('forum/post/<int:post_id>/delete/', views.delete_post, name='delete_post'),

    path('api/latest-posts/', views.latest_forum_posts, name='latest_forum_posts'),
    
    path('groups/', views.group_list, name='group_list'),
    path('group/create/', views.create_group, name='create_group'),
    path('group/<int:group_id>/', views.group_detail, name='group_detail'),
    path('group/<int:group_id>/join/', views.join_group, name='join_group'),
    path('group/<int:group_id>/leave/', views.leave_group, name='leave_group'),
    path('group/<int:group_id>/post/create/', views.create_group_post, name='create_group_post'),
    path('group/<int:group_id>/applications/', views.manage_applications, name='manage_applications'),
    path('group/<int:group_id>/settings/', views.group_settings, name='group_settings'),
    path('group/<int:group_id>/members/', views.member_management, name='member_management'),
    path('group/<int:group_id>/members/api/', views.get_group_members, name='get_group_members'),
    path('post/<int:post_id>/delete/', views.delete_group_post, name='delete_group_post'),
    path('post/<int:post_id>/report/', views.report_group_post, name='report_group_post'),
    path('post/<int:post_id>/', views.group_post_detail, name='group_post_detail'),
    path('group/post/<int:post_id>/delete/', views.delete_group_post, name='delete_group_post'),

    path('post/<int:post_id>/', views.group_post_detail, name='group_post_detail'),
    path('post/<int:post_id>/like/', views.like_group_post, name='like_group_post'),
    path('group/post/<int:post_id>/comment/', views.add_group_comment, name='add_group_comment'),
    path('comment/<int:comment_id>/delete/', views.delete_comment, name='delete_comment'),
]
