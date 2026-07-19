from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.contrib import messages
from django.utils import timezone
from .models import ChatSession, ChatMessage, MoodDiary
from .forms import ChatSessionForm, MoodDiaryForm
from .services.ai_service import ChatbotService

@login_required
def chat_home(request):
    """聊天首页"""
    # 获取用户的聊天会话
    sessions = ChatSession.objects.filter(
        user=request.user
    ).order_by('-updated_at')[:10]
    
    # 调试：打印会话信息
    print(f"用户 {request.user.username} 的会话数量: {sessions.count()}")
    for s in sessions:
        print(f"会话ID: {s.id}, 标题: {s.title}, 是否活跃: {s.is_active}")
    
    # 心情日记
    recent_diaries = MoodDiary.objects.filter(
        user=request.user
    ).order_by('-created_at')[:5]
    
    context = {
        'sessions': sessions,
        'recent_diaries': recent_diaries,
    }
    return render(request, 'chatbot/home.html', context)


@login_required
def new_chat(request):
    """新建聊天"""
    if request.method == 'POST':
        form = ChatSessionForm(request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            session.user = request.user
            session.save()
            
            # 添加欢迎语
            welcome_message = ChatMessage.objects.create(
                session=session,
                sender='bot',
                content="你好呀，我是你的情绪树洞。有什么想说的都可以告诉我，我会一直在这里陪着你。"
            )
            
            return redirect('chatbot:chat_room', session_id=session.id)
    else:
        form = ChatSessionForm()
    
    return render(request, 'chatbot/new_chat.html', {'form': form})


@login_required
def chat_room(request, session_id):
    """聊天室"""
    session = get_object_or_404(ChatSession, id=session_id, user=request.user)
    
    # 获取历史消息
    messages_list = session.messages.all().order_by('created_at')
    
    # 如果会话已结束，显示只读模式（不能发送新消息）
    is_readonly = not session.is_active
    
    context = {
        'session': session,
        'messages': messages_list,
        'is_readonly': is_readonly,
    }
    return render(request, 'chatbot/chat_room.html', context)


@login_required
def send_message(request, session_id):
    """发送消息（API）"""
    if request.method != 'POST':
        return JsonResponse({'error': '方法不允许'}, status=405)
    
    session = get_object_or_404(ChatSession, id=session_id, user=request.user)
    
    if not session.is_active:
        return JsonResponse({'error': '会话已结束'}, status=400)
    
    user_message = request.POST.get('message', '').strip()
    if not user_message:
        return JsonResponse({'error': '消息不能为空'}, status=400)
    
    # 保存用户消息
    user_msg = ChatMessage.objects.create(
        session=session,
        sender='user',
        content=user_message
    )
    
    # 分析情绪
    try:
        emotion_result = ChatbotService.analyze_emotion(user_message)
        user_msg.emotion_score = emotion_result['sentiment']['score']
        user_msg.emotion_label = emotion_result['emotion']['primary_emotion']
        user_msg.keywords = emotion_result['keywords']
        user_msg.has_danger_words = emotion_result['danger']['has_danger']
        user_msg.danger_words = emotion_result['danger']['words']
        user_msg.save()
    except:
        pass
    
    # 获取历史消息（用于上下文）
    history = session.messages.exclude(id=user_msg.id).order_by('-created_at')[:10]
    chat_history = [{'sender': m.sender, 'content': m.content} for m in history][::-1]
    
    # 获取AI回复
    bot_response = ChatbotService.get_response(user_message, chat_history)
    
    # 保存AI消息
    bot_msg = ChatMessage.objects.create(
        session=session,
        sender='bot',
        content=bot_response
    )
    
    # 更新会话
    session.message_count += 2
    session.save()
    
    # 返回JSON响应
    return JsonResponse({
        'success': True,
        'user_message': {
            'id': user_msg.id,
            'content': user_msg.content,
            'time': user_msg.created_at.strftime('%H:%M')
        },
        'bot_message': {
            'id': bot_msg.id,
            'content': bot_msg.content,
            'time': bot_msg.created_at.strftime('%H:%M')
        }
    })


@login_required
def end_chat(request, session_id):
    """结束聊天"""
    session = get_object_or_404(ChatSession, id=session_id, user=request.user)
    
    if request.method == 'POST':
        session.end_session()
        messages.success(request, '对话已结束，下次见~')
        return redirect('chatbot:chat_home')
    
    return render(request, 'chatbot/end_chat.html', {'session': session})


@login_required
def mood_diary(request):
    """心情日记"""
    if request.method == 'POST':
        form = MoodDiaryForm(request.POST)
        if form.is_valid():
            diary = form.save(commit=False)
            diary.user = request.user
            
            # 分析情绪
            from emotion.services import EmotionAnalyzer
            result = EmotionAnalyzer.analyze_full(diary.content)
            diary.emotion_score = result['sentiment']['score']
            diary.keywords = result['keywords']
            
            diary.save()
            messages.success(request, '心情记录成功')
            return redirect('chatbot:mood_diary_list')
    else:
        form = MoodDiaryForm()
    
    return render(request, 'chatbot/mood_diary.html', {'form': form})


@login_required
def mood_diary_list(request):
    """心情日记列表"""
    diaries = MoodDiary.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'chatbot/mood_diary_list.html', {'diaries': diaries})

@login_required
def mood_diary_detail(request, diary_id):
    """心情日记详情"""
    diary = get_object_or_404(MoodDiary, id=diary_id, user=request.user)
    
    # 获取上一篇和下一篇日记
    prev_diary = MoodDiary.objects.filter(
        user=request.user, 
        created_at__gt=diary.created_at
    ).order_by('created_at').first()
    
    next_diary = MoodDiary.objects.filter(
        user=request.user, 
        created_at__lt=diary.created_at
    ).order_by('-created_at').first()
    
    context = {
        'diary': diary,
        'prev_diary': prev_diary,
        'next_diary': next_diary,
    }
    return render(request, 'chatbot/mood_diary_detail.html', context)