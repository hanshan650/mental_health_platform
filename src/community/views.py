from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.http import HttpResponseForbidden
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import ForumPost, ForumPostComment, GroupPostComment, GroupPostLike
from .forms import ForumPostForm, ForumPostCommentForm, GroupPostCommentForm
from django.db.models import Q
from django.http import JsonResponse

from django.views.decorators.http import require_POST

from django.contrib import messages
from .models import SupportGroup, GroupMembership, GroupPost
from .forms import SupportGroupForm, GroupPostForm
from django.db import models

@login_required
def community_home(request):
    return render(request, 'community/community_home.html')

# ==================== 论坛相关视图 ====================

@login_required
def forum_list(request):
    q = request.GET.get('q', '')
    category = request.GET.get('category', '')
    page_number = request.GET.get('page', '1')

    posts = ForumPost.objects.all().prefetch_related('comments')


    if q:
        posts = posts.filter(Q(title__icontains=q) | Q(author__username__icontains=q))

    if category:
        posts = posts.filter(category=category)

    posts = posts.order_by('-created_at')
    paginator = Paginator(posts, 10)

    try:
        page_number = int(page_number)
        if page_number < 1:
            page_number = 1
    except (ValueError, TypeError):
        page_number = 1

    try:
        page_obj = paginator.page(page_number)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    context = {
        'posts': page_obj,
        'page_obj': page_obj,
        'is_paginated': paginator.num_pages > 1,
    }
    return render(request, 'community/forum_list.html', context)

@login_required
def create_post(request):
    if request.method == 'POST':
        form = ForumPostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            return redirect('community:forum_list')
    else:
        form = ForumPostForm()

    return render(request, 'community/create_post.html', {'form': form})


@login_required
def post_detail(request, post_id):
    post = get_object_or_404(ForumPost, id=post_id)
    comments = ForumPostComment.objects.filter(post=post).order_by('-created_at')
    return (render(request, 'community/post_detail.html', {
        'post': post,
        'comments': comments,
    }
                   )
            )
@login_required
def add_comment(request, post_id):
    post = get_object_or_404(ForumPost, id=post_id)
    if request.method == 'POST':
        form = ForumPostCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
            return redirect('community:post_detail', post_id=post.id)
    return redirect('community:post_detail', post_id=post.id)

@login_required
def edit_post(request, post_id):
    post = get_object_or_404(ForumPost, id=post_id)
    if request.user != post.author:
        return HttpResponseForbidden("您无权编辑该帖子")

    if request.method == 'POST':
        form = ForumPostForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            return redirect('accounts:self_space')
    else:
        form = ForumPostForm(instance=post)

    return render(request, 'community/edit_post.html', {'form': form, 'post': post})

@login_required
def delete_post(request, post_id):
    post = get_object_or_404(ForumPost, id=post_id)
    if request.user != post.author:
        return HttpResponseForbidden("您无权删除该帖子")

    if request.method == 'POST':
        post.delete()
        return redirect('accounts:self_space')

    return render(request, 'community/confirm_delete.html', {'post': post})


@login_required
def latest_forum_posts(request):
    """
    首页：获取最新论坛帖子（用于轮播）
    """
    posts = (
        ForumPost.objects
        .select_related('author')
        .order_by('-created_at')[:5]
    )

    data = []
    for post in posts:
        data.append({
            'id': post.id,
            'title': post.title,
            'author': post.author.username,
            'category': post.category,
            'created_at': post.created_at.strftime('%Y-%m-%d'),
        })

    return JsonResponse({'posts': data})


@login_required
def group_list(request):
    """小组列表页"""
    categories = SupportGroup.CATEGORY_CHOICES
    category = request.GET.get('category', '')
    q = request.GET.get('q', '')
    
    # 获取所有小组
    groups = SupportGroup.objects.all()
    
    if q:
        groups = groups.filter(Q(name__icontains=q) | Q(description__icontains=q))
    
    if category:
        groups = groups.filter(category=category)
    
    # 分页
    paginator = Paginator(groups.order_by('-created_at'), 12)
    page = request.GET.get('page', 1)
    
    try:
        groups_page = paginator.page(page)
    except EmptyPage:
        groups_page = paginator.page(paginator.num_pages)
    
    # 获取用户已加入的小组ID列表
    user_joined_group_ids = []
    if request.user.is_authenticated:
        user_joined_group_ids = request.user.joined_groups.values_list('id', flat=True)
    
    context = {
        'categories': categories,
        'groups': groups_page,
        'current_category': category,
        'search_query': q,
        'user_joined_group_ids': list(user_joined_group_ids),  # 传递给模板
    }
    return render(request, 'community/group_list.html', context)


@login_required
def group_detail(request, group_id):
    """小组详情页"""
    group = get_object_or_404(SupportGroup, id=group_id)
    
    # 检查用户是否是成员
    membership = None
    is_member = False
    is_admin = False
    
    if request.user.is_authenticated:
        try:
            membership = GroupMembership.objects.get(user=request.user, group=group)
            is_member = membership.status == 'approved'
            is_admin = membership.role in ['admin', 'creator']
        except GroupMembership.DoesNotExist:
            pass
    
    # 获取管理员列表 - 按创建者优先排序
    admins = group.members.filter(
        groupmembership__role__in=['admin', 'creator']
    ).annotate(
        role_order=models.Case(
            models.When(groupmembership__role='creator', then=models.Value(1)),
            models.When(groupmembership__role='admin', then=models.Value(2)),
            default=models.Value(3),
            output_field=models.IntegerField(),
        )
    ).order_by('role_order', 'username').distinct()
    
    # 获取活跃成员 - 按角色排序（创建者 > 管理员 > 成员）
    active_members = group.members.filter(
        groupmembership__status='approved'
    ).annotate(
        role_order=models.Case(
            models.When(groupmembership__role='creator', then=models.Value(1)),
            models.When(groupmembership__role='admin', then=models.Value(2)),
            models.When(groupmembership__role='member', then=models.Value(3)),
            default=models.Value(4),
            output_field=models.IntegerField(),
        )
    ).order_by('role_order', '-groupmembership__last_active')[:8]
    
    # 获取帖子
    posts = GroupPost.objects.filter(group=group).select_related('author')
    
    if not is_member and group.visibility != 'public':
        # 非公开小组，非成员只能看到公告
        posts = posts.filter(post_type='announcement')
    
    posts = posts.order_by('-is_pinned', '-created_at')
    
    context = {
        'group': group,
        'is_member': is_member,
        'is_admin': is_admin,
        'membership': membership,
        'admins': admins,
        'active_members': active_members,
        'posts': posts[:20],
    }
    return render(request, 'community/group_detail.html', context)


@login_required
def create_group(request):
    """创建小组"""
    if request.method == 'POST':
        form = SupportGroupForm(request.POST, request.FILES)
        if form.is_valid():
            group = form.save(commit=False)
            group.creator = request.user
            group.save()
            
            # 创建者自动成为管理员和成员
            GroupMembership.objects.create(
                user=request.user,
                group=group,
                role='creator',
                status='approved'
            )
            
            messages.success(request, f'小组 "{group.name}" 创建成功！')
            return redirect('community:group_detail', group_id=group.id)
    else:
        form = SupportGroupForm()
    
    return render(request, 'community/create_group.html', {'form': form})


@login_required
def join_group(request, group_id):
    """加入小组"""
    if request.method != 'POST':
        return redirect('community:group_detail', group_id=group_id)
    
    group = get_object_or_404(SupportGroup, id=group_id)
    
    # 检查是否已经加入或申请中
    existing = GroupMembership.objects.filter(user=request.user, group=group).first()
    if existing:
        if existing.status == 'pending':
            messages.warning(request, '你的申请已在审核中')
        elif existing.status == 'approved':
            messages.info(request, '你已经加入该小组')
        else:
            messages.error(request, '无法加入该小组')
        return redirect('community:group_detail', group_id=group.id)
    
    if group.requires_approval:
        # 需要审核
        membership = GroupMembership.objects.create(
            user=request.user,
            group=group,
            status='pending'
        )
        messages.success(request, '申请已提交，请等待管理员审核')
        
        # 发送通知给管理员
        notify_admins_new_application(request.user, group, membership)
        
    else:
        # 直接加入
        membership = GroupMembership.objects.create(
            user=request.user,
            group=group,
            status='approved'
        )
        group.update_member_count()
        messages.success(request, f'成功加入小组 "{group.name}"')
    
    return redirect('community:group_detail', group_id=group.id)


def notify_admins_new_application(user, group, membership):
    """通知管理员有新申请"""
    # 获取所有管理员
    admins = group.members.filter(
        groupmembership__role__in=['admin', 'creator']
    )
    
    # 创建站内通知（如果有 Notification 模型）
    # for admin in admins:
    #     Notification.objects.create(
    #         user=admin,
    #         title='新成员申请',
    #         content=f'{user.username} 申请加入小组 "{group.name}"',
    #         link=reverse('community:manage_applications', args=[group.id])
    #     )
    
    # 发送邮件通知（可选）
    # if admins.exists():
    #     admin_emails = [admin.email for admin in admins if admin.email]
    #     if admin_emails:
    #         send_mail(
    #             subject=f'【新申请】{user.username} 申请加入 {group.name}',
    #             message=f'{user.username} 申请加入您管理的小组 "{group.name}"，请及时处理。',
    #             from_email=settings.DEFAULT_FROM_EMAIL,
    #             recipient_list=admin_emails,
    #             fail_silently=True,
    #         )


@login_required
def leave_group(request, group_id):
    """退出小组"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    
    group = get_object_or_404(SupportGroup, id=group_id)
    
    if group.creator == request.user:
        messages.error(request, '创建者不能退出小组，可以转让或删除小组')
        return redirect('community:group_detail', group_id=group.id)
    
    deleted, _ = GroupMembership.objects.filter(
        user=request.user, group=group
    ).delete()
    
    if deleted:
        group.update_member_count()
        messages.success(request, '已退出小组')
    else:
        messages.warning(request, '你不是该小组成员')
    
    return redirect('community:group_list')


@login_required
def create_group_post(request, group_id):
    """在小组中发布帖子"""
    group = get_object_or_404(SupportGroup, id=group_id)
    
    # 检查成员权限
    membership = GroupMembership.objects.filter(
        user=request.user, group=group, status='approved'
    ).first()
    
    if not membership:
        messages.error(request, '只有小组成员才能发布帖子')
        return redirect('community:group_detail', group_id=group.id)
    
    if request.method == 'POST':
        form = GroupPostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.group = group
            post.author = request.user
            post.save()
            
            group.update_post_count()
            messages.success(request, '帖子发布成功')
            return redirect('community:group_detail', group_id=group.id)
    else:
        form = GroupPostForm()
    
    return render(request, 'community/create_group_post.html', {
        'form': form,
        'group': group
    })


@login_required
def manage_applications(request, group_id):
    """管理成员申请"""
    group = get_object_or_404(SupportGroup, id=group_id)
    
    # 检查当前用户是否有管理权限
    try:
        membership = GroupMembership.objects.get(user=request.user, group=group)
        if membership.role not in ['admin', 'creator']:
            messages.error(request, '你没有权限管理该小组')
            return redirect('community:group_detail', group_id=group.id)
    except GroupMembership.DoesNotExist:
        messages.error(request, '你不是该小组成员')
        return redirect('community:group_detail', group_id=group.id)
    
    # 获取所有待审核的申请
    pending_applications = GroupMembership.objects.filter(
        group=group,
        status='pending'
    ).select_related('user')
    
    if request.method == 'POST':
        application_id = request.POST.get('application_id')
        action = request.POST.get('action')  # 'approve' or 'reject'
        
        try:
            application = GroupMembership.objects.get(id=application_id, group=group)
            
            if action == 'approve':
                application.status = 'approved'
                application.save()
                group.update_member_count()
                messages.success(request, f'已批准 {application.user.username} 的申请')
                
                # 通知用户申请通过
                # Notification.objects.create(
                #     user=application.user,
                #     title='申请通过',
                #     content=f'你加入小组 "{group.name}" 的申请已通过',
                #     link=reverse('community:group_detail', args=[group.id])
                # )
                
            elif action == 'reject':
                application.delete()
                messages.success(request, f'已拒绝 {application.user.username} 的申请')
                
        except GroupMembership.DoesNotExist:
            messages.error(request, '申请不存在')
        
        return redirect('community:manage_applications', group_id=group.id)
    
    context = {
        'group': group,
        'applications': pending_applications,
    }
    return render(request, 'community/manage_applications.html', context)



@login_required
def group_settings(request, group_id):
    """小组设置"""
    group = get_object_or_404(SupportGroup, id=group_id)
    
    # 检查权限（只有管理员和创建者可以设置）
    try:
        membership = GroupMembership.objects.get(user=request.user, group=group)
        if membership.role not in ['admin', 'creator']:
            messages.error(request, '你没有权限修改小组设置')
            return redirect('community:group_detail', group_id=group.id)
    except GroupMembership.DoesNotExist:
        messages.error(request, '你不是该小组成员')
        return redirect('community:group_detail', group_id=group.id)
    
    if request.method == 'POST':
        form = SupportGroupForm(request.POST, request.FILES, instance=group)
        if form.is_valid():
            form.save()
            messages.success(request, '小组设置已更新')
            return redirect('community:group_detail', group_id=group.id)
    else:
        form = SupportGroupForm(instance=group)
    
    return render(request, 'community/group_settings.html', {
        'form': form,
        'group': group
    })


@login_required
def member_management(request, group_id):
    """成员管理"""
    group = get_object_or_404(SupportGroup, id=group_id)
    
    # 检查权限
    try:
        membership = GroupMembership.objects.get(user=request.user, group=group)
        if membership.role not in ['admin', 'creator']:
            messages.error(request, '你没有权限管理成员')
            return redirect('community:group_detail', group_id=group.id)
    except GroupMembership.DoesNotExist:
        messages.error(request, '你不是该小组成员')
        return redirect('community:group_detail', group_id=group.id)
    
    # 获取所有成员
    members = GroupMembership.objects.filter(
        group=group
    ).select_related('user').order_by('-role', 'joined_at')
    
    if request.method == 'POST':
        member_id = request.POST.get('member_id')
        action = request.POST.get('action')
        
        try:
            target_membership = GroupMembership.objects.get(id=member_id, group=group)
            
            # 不能操作自己
            if target_membership.user == request.user:
                messages.error(request, '不能对自己执行此操作')
                return redirect('community:member_management', group_id=group.id)
            
            # 不能操作创建者
            if target_membership.user == group.creator:
                messages.error(request, '不能对创建者执行此操作')
                return redirect('community:member_management', group_id=group.id)
            
            if action == 'set_admin':
                target_membership.role = 'admin'
                target_membership.save()
                messages.success(request, f'已将 {target_membership.user.username} 设为管理员')
                
            elif action == 'remove_admin':
                target_membership.role = 'member'
                target_membership.save()
                messages.success(request, f'已移除 {target_membership.user.username} 的管理员权限')
                
            elif action == 'kick':
                target_membership.delete()
                group.update_member_count()
                messages.success(request, f'已将 {target_membership.user.username} 移出小组')
                
            elif action == 'ban':
                target_membership.status = 'banned'
                target_membership.save()
                messages.success(request, f'已禁言 {target_membership.user.username}')
                
            elif action == 'unban':
                target_membership.status = 'approved'
                target_membership.save()
                messages.success(request, f'已解除 {target_membership.user.username} 的禁言')
                
        except GroupMembership.DoesNotExist:
            messages.error(request, '成员不存在')
        
        return redirect('community:member_management', group_id=group.id)
    
    context = {
        'group': group,
        'members': members,
    }
    return render(request, 'community/member_management.html', context)

@login_required
def get_group_members(request, group_id):
    """获取小组全部成员（用于模态框）"""
    group = get_object_or_404(SupportGroup, id=group_id)
    
    # 获取所有已批准的成员，按角色排序
    # 排序规则：创建者(creator) > 管理员(admin) > 成员(member)
    members = GroupMembership.objects.filter(
        group=group,
        status='approved'
    ).select_related('user').order_by(
        models.Case(
            models.When(role='creator', then=models.Value(1)),
            models.When(role='admin', then=models.Value(2)),
            models.When(role='member', then=models.Value(3)),
            default=models.Value(4),
            output_field=models.IntegerField(),
        ),
        'joined_at'  # 同角色按加入时间排序
    )
    
    members_data = []
    for membership in members:
        member_data = {
            'id': membership.user.id,
            'username': membership.user.username,
            'role': membership.role,
            'role_display': dict(GroupMembership.ROLE_CHOICES).get(membership.role, '成员'),
            'joined_at': membership.joined_at.strftime('%Y-%m-%d %H:%M'),
            'last_active': membership.last_active.strftime('%Y-%m-%d %H:%M'),
            'is_creator': membership.user == group.creator,
            'avatar_url': None,  # 如果有头像字段可以添加
        }
        members_data.append(member_data)
    
    return JsonResponse({
        'success': True,
        'members': members_data,
        'total': len(members_data)
    })

@login_required
def delete_group_post(request, post_id):
    print("="*50)
    print(f"进入 delete_group_post 函数")
    print(f"POST ID: {post_id}")
    print(f"请求方法: {request.method}")
    print(f"当前用户: {request.user.username}")
    print(f"用户ID: {request.user.id}")
    print(f"是否认证: {request.user.is_authenticated}")
    """删除小组帖子"""
    if request.method != 'POST':
        return JsonResponse({'error': '方法不允许'}, status=405)
    
    post = get_object_or_404(GroupPost, id=post_id)
    group = post.group
    
    # 检查权限（自己发的帖子 或 管理员/创建者）
    can_delete = False
    if post.author == request.user:
        can_delete = True
        print(f"作者本人删除: {request.user.username}")
    else:
        # 检查是否是管理员或创建者
        try:
            membership = GroupMembership.objects.get(user=request.user, group=group)
            if membership.role in ['admin', 'creator']:
                can_delete = True
                print(f"管理员删除: {request.user.username}, 角色: {membership.role}")
        except GroupMembership.DoesNotExist:
            print(f"用户 {request.user.username} 不是小组成员")
            pass
    
    if not can_delete:
        messages.error(request, '你没有权限删除此帖子')
        return redirect('community:group_detail', group_id=group.id)
    
    # 删除帖子
    post_title = post.title
    post.delete()
    group.update_post_count()
    messages.success(request, f'帖子 "{post_title}" 已删除')
    print(f"帖子删除成功: {post_title}")
    
    return redirect('community:group_detail', group_id=group.id)


@login_required
def report_group_post(request, post_id):
    """举报小组帖子"""
    if request.method != 'POST':
        return JsonResponse({'error': '方法不允许'}, status=405)
    
    post = get_object_or_404(GroupPost, id=post_id)
    
    # 这里可以创建举报记录
    reason = request.POST.get('reason', '')
    
    # TODO: 创建举报记录
    # Report.objects.create(
    #     user=request.user,
    #     post=post,
    #     reason=reason
    # )
    
    messages.success(request, '举报已提交，我们会尽快处理')
    
    return redirect('community:group_detail', group_id=post.group.id)

@login_required
def group_post_detail(request, post_id):
    """小组帖子详情页"""
    post = get_object_or_404(GroupPost, id=post_id)
    group = post.group
    
    # 检查是否是成员（非成员不能看）
    is_member = False
    if request.user.is_authenticated:
        is_member = GroupMembership.objects.filter(
            user=request.user, 
            group=group, 
            status='approved'
        ).exists()
    
    # 如果不是成员且不是公开小组，拒绝访问
    if not is_member and group.visibility != 'public':
        messages.error(request, '只有小组成员才能查看帖子')
        return redirect('community:group_detail', group_id=group.id)
    
    # 增加浏览次数
    post.view_count += 1
    post.save(update_fields=['view_count'])
    
    # 获取评论（如果有评论模型）
    # comments = GroupPostComment.objects.filter(post=post).order_by('created_at')
    
    context = {
        'post': post,
        'group': group,
        'is_member': is_member,
        'is_admin': GroupMembership.objects.filter(
            user=request.user, 
            group=group, 
            role__in=['admin', 'creator']
        ).exists() if request.user.is_authenticated else False,
    }
    return render(request, 'community/group_post_detail.html', context)

@login_required
def group_post_detail(request, post_id):
    """小组帖子详情页"""
    post = get_object_or_404(GroupPost, id=post_id)
    group = post.group
    
    # 检查是否是成员（非成员不能看）
    is_member = False
    if request.user.is_authenticated:
        is_member = GroupMembership.objects.filter(
            user=request.user, 
            group=group, 
            status='approved'
        ).exists()
    
    # 如果不是成员且不是公开小组，拒绝访问
    if not is_member and group.visibility != 'public':
        messages.error(request, '只有小组成员才能查看帖子')
        return redirect('community:group_detail', group_id=group.id)
    
    # 增加浏览次数
    post.view_count += 1
    post.save(update_fields=['view_count'])
    
    # 检查当前用户是否点赞
    user_liked = False
    if request.user.is_authenticated:
        user_liked = GroupPostLike.objects.filter(user=request.user, post=post).exists()
    
    # 获取评论
    comments = post.comments.filter(parent__isnull=True).select_related('author').prefetch_related('replies__author')
    
    # 评论表单
    comment_form = GroupPostCommentForm()
    
    context = {
        'post': post,
        'group': group,
        'is_member': is_member,
        'is_admin': GroupMembership.objects.filter(
            user=request.user, 
            group=group, 
            role__in=['admin', 'creator']
        ).exists() if request.user.is_authenticated else False,
        'user_liked': user_liked,
        'comments': comments,
        'comment_form': comment_form,
    }
    return render(request, 'community/group_post_detail.html', context)


@login_required
@require_POST
def like_group_post(request, post_id):
    """点赞/取消点赞帖子"""
    post = get_object_or_404(GroupPost, id=post_id)
    
    # 检查是否有权限（小组成员）
    is_member = GroupMembership.objects.filter(
        user=request.user, 
        group=post.group, 
        status='approved'
    ).exists()
    
    if not is_member:
        return JsonResponse({'error': '只有小组成员才能点赞'}, status=403)
    
    like, created = GroupPostLike.objects.get_or_create(user=request.user, post=post)
    
    if not created:
        # 已经点赞过，取消点赞
        like.delete()
        post.like_count -= 1
        post.save(update_fields=['like_count'])
        liked = False
    else:
        # 新点赞
        post.like_count += 1
        post.save(update_fields=['like_count'])
        liked = True
    
    return JsonResponse({
        'liked': liked,
        'like_count': post.like_count
    })


# community/views.py

@login_required
def add_forum_comment(request, post_id):
    """添加论坛帖子评论"""
    post = get_object_or_404(ForumPost, id=post_id)
    
    if request.method == 'POST':
        form = ForumPostCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
            messages.success(request, '评论发布成功')
        else:
            messages.error(request, '评论内容不能为空')
    
    return redirect('community:post_detail', post_id=post.id)


@login_required
def add_group_comment(request, post_id):
    """添加小组帖子评论"""
    post = get_object_or_404(GroupPost, id=post_id)
    
    # 检查是否有权限（小组成员）
    is_member = GroupMembership.objects.filter(
        user=request.user, 
        group=post.group, 
        status='approved'
    ).exists()
    
    if not is_member:
        messages.error(request, '只有小组成员才能评论')
        return redirect('community:group_detail', group_id=post.group.id)
    
    if request.method == 'POST':
        form = GroupPostCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.author = request.user
            comment.save()
            
            # 更新评论计数
            post.comment_count += 1
            post.save(update_fields=['comment_count'])
            
            messages.success(request, '评论发布成功')
        else:
            messages.error(request, '评论内容不能为空')
    
    return redirect('community:group_post_detail', post_id=post.id)


@login_required
def delete_comment(request, comment_id):
    """删除评论"""
    comment = get_object_or_404(GroupPostComment, id=comment_id)
    post = comment.post
    
    # 检查权限（作者本人或管理员）
    is_admin = GroupMembership.objects.filter(
        user=request.user, 
        group=post.group, 
        role__in=['admin', 'creator']
    ).exists()
    
    if request.user != comment.author and not is_admin:
        messages.error(request, '你没有权限删除此评论')
        return redirect('community:group_post_detail', post_id=post.id)
    
    if request.method == 'POST':
        comment.delete()
        
        # 更新评论计数
        post.comment_count = post.comments.count()
        post.save(update_fields=['comment_count'])
        
        messages.success(request, '评论已删除')
    
    return redirect('community:group_post_detail', post_id=post.id)