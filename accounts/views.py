# accounts/views.py
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from community.models import ForumPost
from .forms import UserRegisterForm, UserLoginForm, CustomPasswordChangeForm, FamilyAccountForm
from .models import CustomUser

from emotion.services import TrendAnalyzer, EmotionAnalyzer
from emotion.services.trend_analyzer import TrendAnalyzer
from emotion.models import EmotionRecord
from assessments.models import AssessmentSession, AIEvaluation, AIAnswer
import json

# 注册
def register_view(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, '注册成功！')
            return redirect('accounts:profile')
    else:
        form = UserRegisterForm()
    return render(request, 'accounts/register.html', {'form': form})

# 登录
def login_view(request):
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')

            # 支持用户名/邮箱/手机号登录
            user = authenticate(request, username=username, password=password)
            if not user:
                # 按邮箱查找
                try:
                    user_obj = CustomUser.objects.get(email=username)
                    user = authenticate(request, username=user_obj.username, password=password)
                except CustomUser.DoesNotExist:
                    pass
            if not user:
                # 按手机号查找
                try:
                    user_obj = CustomUser.objects.get(phone=username)
                    user = authenticate(request, username=user_obj.username, password=password)
                except CustomUser.DoesNotExist:
                    pass

            if user:
                login(request, user)
                messages.success(request, '登录成功！')
                return redirect('index')
            else:
                messages.error(request, '登录失败，用户名或密码错误。')
    else:
        form = UserLoginForm()
    return render(request, 'accounts/login.html', {'form': form})

# 登出
@login_required
def logout_view(request):
    logout(request)
    messages.success(request, '您已退出登录。')
    return redirect('accounts:login')

# 用户资料页（可修改基本信息）
@login_required
def profile_view(request):
    if request.method == 'POST':
        user = request.user
        user.age = request.POST.get('age') or user.age
        user.gender = request.POST.get('gender') or user.gender
        user.anonymous_level = request.POST.get('anonymous_level') or user.anonymous_level
        user.save()
        messages.success(request, '资料更新成功！')
        return redirect('accounts:self_space')
    return render(request, 'accounts/profile.html')

# 家庭账户关联
@login_required
def family_account_view(request):
    if request.method == 'POST':
        form = FamilyAccountForm(request.POST)
        if form.is_valid():
            fam_username = form.cleaned_data['family_username']
            try:
                fam_user = CustomUser.objects.get(username=fam_username)
                # 建立关联（授权家人查看）
                fam_user.family_account = request.user
                fam_user.save()
                messages.success(request, f'成功关联家庭成员：{fam_username}')
                return redirect('accounts:family_account')
            except CustomUser.DoesNotExist:
                messages.error(request, '未找到该用户，请确认用户名正确。')
    else:
        form = FamilyAccountForm()
    family_members = request.user.family_members.all()
    return render(request, 'accounts/family_account.html', {'form': form, 'family_members': family_members})

# 修改密码
@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = CustomPasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            messages.success(request, '密码修改成功！')
            return redirect('accounts:self_space')
        else:
            messages.error(request, '请检查输入内容。')
    else:
        form = CustomPasswordChangeForm(user=request.user)
    return render(request, 'accounts/change_password.html', {'form': form})

# 个人空间视图（修改这里）
@login_required
def self_space_view(request):
    user = request.user
    
    # 获取用户发布的帖子
    posts = ForumPost.objects.filter(author=user).order_by('-created_at')
    
    # 获取用户加入的小组（如果存在）
    user_groups = []
    if hasattr(user, 'joined_groups'):
        user_groups = user.joined_groups.all()
    
    # 获取用户的评估记录总数（用于显示）
    total_assessments = AssessmentSession.objects.filter(user=user).count()
    
    # 获取最近的2条评估记录
    recent_assessments = AssessmentSession.objects.filter(
        user=user
    ).order_by('-created_at')[:2]  # 只取最近2条
    
    # 为每个评估添加额外信息
    assessment_list = []
    for assessment in recent_assessments:
        # 获取评估结果
        evaluation = assessment.evaluations.first()
        
        # 获取回答数量
        answer_count = AIAnswer.objects.filter(
            question__session=assessment
        ).count()
        
        # 构建评估数据
        assessment_data = {
            'id': assessment.id,
            'created_at': assessment.created_at,
            'completed_at': assessment.completed_at,
            'stress_score': evaluation.stress_score if evaluation else 0,
            'stress_level': evaluation.stress_level if evaluation else '未知',
            'ai_summary': evaluation.ai_summary if evaluation else None,
            'answer_count': answer_count,
        }
        assessment_list.append(assessment_data)
    
    # 调试信息
    print(f"用户 {user.username} 的总评估记录数: {total_assessments}")
    print(f"显示最近 {len(assessment_list)} 条评估记录")
    
    context = {
        'user': user,
        'posts': posts,
        'user_groups': user_groups,
        'assessments': assessment_list,  # 只包含最近2条
        'total_assessments': total_assessments,  # 总记录数
    }
    
    return render(request, 'accounts/self_space.html', context)

@login_required
def emotion_trend(request):
    """情绪趋势页面"""
    return render(request, 'accounts/emotion_trend.html')

@login_required
def get_emotion_data(request):
    """获取情绪数据的API（供AJAX调用）"""
    days = int(request.GET.get('days', 30))
    
    # 获取趋势数据
    trend = TrendAnalyzer.get_user_trend(request.user, days)
    
    # 获取情绪分布
    distribution = TrendAnalyzer.get_emotion_distribution(request.user, days)
    
    # 获取最近记录
    recent_records = EmotionRecord.objects.filter(
        user=request.user
    ).order_by('-created_at')[:10].values(
        'id', 'emotion_type', 'sentiment_score', 
        'source_text', 'created_at', 'has_danger_words'
    )
    
    return JsonResponse({
        'trend': trend,
        'distribution': distribution,
        'recent_records': list(recent_records)
    })