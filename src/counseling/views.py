# counseling/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from django.utils import timezone
import json
import uuid

from .models import CounselingRoom, CounselingReport, ConsultationEmotionRecord
from .services.emotion_assist import EmotionAssistService
from accounts.models import CustomUser

from django.contrib.admin.views.decorators import staff_member_required


# ==================== 辅导员端 ====================

@login_required
def counselor_dashboard(request):
    """辅导员仪表盘"""
    # 检查是否是辅导员（可以根据角色判断）
    if not request.user.is_counselor and not request.user.is_staff:
        messages.error(request, '您没有权限访问辅导员端')
        return redirect('home')
    
    # 待处理的咨询
    waiting_rooms = CounselingRoom.objects.filter(
        counselor=request.user,
        status='waiting'
    ).select_related('student')
    
    # 进行中的咨询
    active_rooms = CounselingRoom.objects.filter(
        counselor=request.user,
        status='active'
    ).select_related('student')
    
    # 历史咨询
    ended_rooms = CounselingRoom.objects.filter(
        counselor=request.user,
        status='ended'
    ).select_related('student')[:20]
    
    context = {
        'waiting_rooms': waiting_rooms,
        'active_rooms': active_rooms,
        'ended_rooms': ended_rooms,
    }
    return render(request, 'counseling/counselor_dashboard.html', context)


@login_required
def counselor_start_room(request, student_id):
    """辅导员发起咨询"""
    student = get_object_or_404(CustomUser, id=student_id)
    
    # 生成房间码
    room_code = uuid.uuid4().hex[:8].upper()
    
    room = CounselingRoom.objects.create(
        room_code=room_code,
        counselor=request.user,
        student=student,
        status='waiting'
    )
    
    return redirect('counseling:counselor_room', room_code=room.room_code)


@login_required
def counselor_room(request, room_code):
    """辅导员咨询室"""
    room = get_object_or_404(CounselingRoom, room_code=room_code, counselor=request.user)
    
    # 获取历史消息 - 使用正确的模型名
    messages_list = room.messages.all().order_by('created_at')
    
    # 获取历史情绪记录
    emotion_records = room.emotion_records.all().order_by('recorded_at')
    
    context = {
        'room': room,
        'messages': messages_list,
        'emotion_records': emotion_records,
        'student': room.student,
    }
    return render(request, 'counseling/counselor_room.html', context)


@login_required
def counselor_accept_room(request, room_code):
    """辅导员接受咨询"""
    room = get_object_or_404(CounselingRoom, room_code=room_code, counselor=request.user)
    
    room.status = 'active'
    room.start_time = timezone.now()
    room.save()
    
    return redirect('counseling:counselor_room', room_code=room.room_code)


@login_required
def counselor_end_room(request, room_code):
    """辅导员结束咨询"""
    room = get_object_or_404(CounselingRoom, room_code=room_code, counselor=request.user)
    
    if request.method == 'POST':
        room.status = 'ended'
        room.end_time = timezone.now()
        room.save()
        
        # 保存报告
        summary = request.POST.get('summary', '')
        suggestions = request.POST.get('suggestions', '')
        
        CounselingReport.objects.create(
            room=room,
            summary=summary,
            suggestions=suggestions
        )
        
        messages.success(request, '咨询已结束')
        return redirect('counseling:counselor_dashboard')
    
    return render(request, 'counseling/end_room.html', {'room': room})


# ==================== 学生端 ====================

@login_required
def student_dashboard(request):
    """学生仪表盘"""
    # 进行中的咨询
    active_rooms = CounselingRoom.objects.filter(
        student=request.user,
        status='active'
    ).select_related('counselor')
    
    # 等待中的咨询
    waiting_rooms = CounselingRoom.objects.filter(
        student=request.user,
        status='waiting'
    ).select_related('counselor')
    
    # 历史咨询
    ended_rooms = CounselingRoom.objects.filter(
        student=request.user,
        status='ended'
    ).select_related('counselor')[:20]
    
    # 可预约的辅导员列表
    counselors = CustomUser.objects.filter(
        is_counselor=True
    ).exclude(id=request.user.id)[:20]
    
    context = {
        'active_rooms': active_rooms,
        'waiting_rooms': waiting_rooms,
        'ended_rooms': ended_rooms,
        'counselors': counselors,
    }
    return render(request, 'counseling/student_dashboard.html', context)


@login_required
def student_request_room(request, counselor_id):
    """学生发起咨询请求"""
    counselor = get_object_or_404(CustomUser, id=counselor_id)
    
    # 检查是否已有进行中的咨询
    existing = CounselingRoom.objects.filter(
        student=request.user,
        counselor=counselor,
        status__in=['waiting', 'active']
    ).first()
    
    if existing:
        messages.warning(request, '已有进行中的咨询')
        return redirect('counseling:student_room', room_code=existing.room_code)
    
    # 生成房间码
    room_code = uuid.uuid4().hex[:8].upper()
    
    room = CounselingRoom.objects.create(
        room_code=room_code,
        counselor=counselor,
        student=request.user,
        status='waiting'
    )
    
    messages.success(request, '咨询请求已发送，请等待辅导员确认')
    return redirect('counseling:student_dashboard')


@login_required
def student_room(request, room_code):
    """学生咨询室"""
    room = get_object_or_404(CounselingRoom, room_code=room_code, student=request.user)
    
    # 获取历史消息 - 使用正确的模型名
    messages_list = room.messages.all().order_by('created_at')
    
    context = {
        'room': room,
        'messages': messages_list,
        'counselor': room.counselor,
    }
    return render(request, 'counseling/student_room.html', context)


# ==================== API接口 ====================

@login_required
@csrf_exempt
@require_http_methods(["POST"])
def analyze_emotion(request, room_code):
    """分析视频帧情绪（DeepFace）"""
    room = get_object_or_404(CounselingRoom, room_code=room_code)

    # 辅导员可代测；学生仅可上传本人画面供本房间分析
    if request.user != room.counselor and request.user != room.student:
        return JsonResponse({'error': '无权操作'}, status=403)
    
    data = json.loads(request.body)
    frame = data.get('frame', '')
    
    if not frame:
        return JsonResponse({'error': '无图像数据'}, status=400)
    
    result = EmotionAssistService.analyze_frame_emotion(frame)
    
    if result['success']:
        # 保存情绪记录
        ConsultationEmotionRecord.objects.create(
            room=room,
            student=room.student,
            emotion_type=result['emotion'],
            emotion_score=result['emotion_score'],
            confidence=result['confidence']
        )
        
        return JsonResponse({
            'success': True,
            'analysis': result
        })
    
    return JsonResponse({'success': False, 'error': result.get('error')})


@login_required
def get_emotion_trend(request, room_code):
    """获取情绪趋势数据"""
    room = get_object_or_404(CounselingRoom, room_code=room_code)
    
    if request.user != room.counselor:
        return JsonResponse({'error': '无权操作'}, status=403)
    
    records = room.emotion_records.all().order_by('recorded_at')
    
    data = []
    for r in records:
        data.append({
            'emotion': r.emotion_type,
            'score': r.emotion_score,
            'time': r.recorded_at.strftime('%H:%M:%S')
        })
    
    # 计算统计数据
    if data:
        avg_score = sum(d['score'] for d in data) / len(data)
    else:
        avg_score = 0
    
    return JsonResponse({
        'trend': data,
        'avg_score': round(avg_score, 2),
        'total_records': len(data)
    })

@login_required
def counselor_management(request):
    """咨询师管理页面"""
    if not request.user.is_counselor and not request.user.is_staff:
        messages.error(request, '您没有权限访问')
        return redirect('home')
    # 获取所有咨询师
    counselors = CustomUser.objects.filter(is_counselor=True).order_by('-date_joined')
    
    # 获取普通用户（可设置为咨询师）
    normal_users = CustomUser.objects.filter(is_counselor=False, is_superuser=False).exclude(id=request.user.id).order_by('username')
    
    context = {
        'counselors': counselors,
        'normal_users': normal_users,
    }
    return render(request, 'counseling/counselor_management.html', context)


@login_required
@staff_member_required
def add_counselor(request, user_id):
    """添加咨询师"""
    user = get_object_or_404(CustomUser, id=user_id)
    user.is_counselor = True
    user.save()
    messages.success(request, f'已将 {user.username} 设为咨询师')
    return redirect('counseling:counselor_management')


@login_required
@staff_member_required
def remove_counselor(request, user_id):
    """移除咨询师"""
    user = get_object_or_404(CustomUser, id=user_id)
    user.is_counselor = False
    user.save()
    messages.success(request, f'已移除 {user.username} 的咨询师资格')
    return redirect('counseling:counselor_management')


@login_required
def get_emotion_status(request, room_code):
    """获取学生当前情绪状态"""
    room = get_object_or_404(CounselingRoom, room_code=room_code)

    # 只有辅导员可以查看
    if request.user != room.counselor:
        return JsonResponse({'error': '无权访问'}, status=403)

    # 获取最新的一条情绪记录
    latest_emotion = ConsultationEmotionRecord.objects.filter(
        room=room,
        student=room.student
    ).order_by('-recorded_at').first()

    if latest_emotion:
        # 获取最近的情绪趋势
        recent_emotions = ConsultationEmotionRecord.objects.filter(
            room=room,
            student=room.student
        ).order_by('-recorded_at')[:20]

        trend_data = [{
            'score': float(e.emotion_score),
            'time': e.recorded_at.strftime('%H:%M:%S')
        } for e in reversed(recent_emotions)]

        return JsonResponse({
            'success': True,
            'current': {
                'emotion': latest_emotion.emotion_type,
                'emotion_score': float(latest_emotion.emotion_score),
                'confidence': float(latest_emotion.confidence),
                'time': latest_emotion.recorded_at.strftime('%H:%M:%S')
            },
            'trend': trend_data
        })

    return JsonResponse({'success': False, 'message': '暂无情绪数据'})


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def api_end_room(request, room_code):
    """结束咨询室"""
    from channels.layers import get_channel_layer
    from asgiref.sync import async_to_sync

    room = get_object_or_404(CounselingRoom, room_code=room_code)

    # 检查权限（只有参与者可以结束）
    if request.user != room.counselor and request.user != room.student:
        return JsonResponse({'success': False, 'error': '无权操作'}, status=403)

    # 更新咨询室状态
    room.status = 'ended'
    room.end_time = timezone.now()
    room.save()

    # 广播房间结束消息
    try:
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f'counseling_{room_code}',
            {
                'type': 'room_ended',
                'message': '咨询已结束'
            }
        )
        print(f"房间结束消息已广播: {room_code}")
    except Exception as e:
        print(f"广播房间结束消息失败: {e}")

    return JsonResponse({'success': True, 'message': '咨询已结束'})
@login_required
def view_report(request, room_code):
    """查看咨询报告"""
    room = get_object_or_404(CounselingRoom, room_code=room_code)
    
    # 只有参与者可以查看
    if request.user != room.counselor and request.user != room.student:
        messages.error(request, '您没有权限查看此报告')
        return redirect('home')
    
    # 获取或创建报告
    report, created = CounselingReport.objects.get_or_create(
        room=room,
        defaults={
            'summary': '',
            'suggestions': '',
            'emotion_trend': [],
            'avg_emotion_score': 0
        }
    )
    
    # 获取情绪记录
    emotion_records = ConsultationEmotionRecord.objects.filter(
        room=room,
        student=room.student
    ).order_by('recorded_at')
    
    # 计算情绪趋势数据
    trend_data = []
    for r in emotion_records:
        trend_data.append({
            'time': r.recorded_at.strftime('%H:%M:%S'),
            'score': r.emotion_score,
            'emotion': r.emotion_type
        })
    
    # 计算平均情绪分
    if emotion_records:
        avg_score = sum(r.emotion_score for r in emotion_records) / len(emotion_records)
    else:
        avg_score = 0
    
    context = {
        'room': room,
        'report': report,
        'trend_data': trend_data,
        'avg_score': round(avg_score, 2),
        'emotion_count': len(emotion_records),
        'is_counselor': request.user == room.counselor,
    }
    return render(request, 'counseling/report_view.html', context)


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def save_report(request, room_code):
    """保存咨询报告（辅导员填写）"""
    room = get_object_or_404(CounselingRoom, room_code=room_code)
    
    # 只有辅导员可以填写报告
    if request.user != room.counselor:
        return JsonResponse({'success': False, 'error': '只有辅导员可以填写报告'}, status=403)
    
    data = json.loads(request.body)
    
    report, created = CounselingReport.objects.update_or_create(
        room=room,
        defaults={
            'summary': data.get('summary', ''),
            'suggestions': data.get('suggestions', ''),
            'main_issues': data.get('main_issues', []),
            'emotion_trend': data.get('emotion_trend', []),
            'avg_emotion_score': data.get('avg_emotion_score', 0),
            'follow_up_needed': data.get('follow_up_needed', False),
            'follow_up_date': data.get('follow_up_date', None)
        }
    )
    
    return JsonResponse({'success': True, 'report_id': report.id})