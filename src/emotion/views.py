# emotion/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib import messages
from .services.camera_service import EmotionCameraService, EmotionFilterGenerator
from .models import EmotionRecord
from chatbot.models import MoodDiary
import json
import logging

logger = logging.getLogger(__name__)


@login_required
def emotion_camera(request):
    """情绪相机页面"""
    return render(request, 'emotion/camera.html')


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def upload_analyze(request):
    """上传图片并分析情绪"""
    try:
        if 'image' not in request.FILES:
            return JsonResponse({'success': False, 'error': '未找到图片文件'})

        image_file = request.FILES['image']

        if not image_file.content_type.startswith('image/'):
            return JsonResponse({'success': False, 'error': '请上传图片文件'})

        if image_file.size > 10 * 1024 * 1024:
            return JsonResponse({'success': False, 'error': '图片不能超过10MB'})

        result = EmotionCameraService.analyze_emotion_from_image(image_file)

        if result['success']:
            # 保存情绪记录
            record = EmotionRecord.objects.create(
                user=request.user,
                emotion_type=result['emotion_type'],
                emotion_score=result['emotion_score'],
                sentiment_score=result['emotion_score'],
                confidence=result['confidence'],
                keywords=['情绪相机', result['dominant_emotion']],
                source_text=f"情绪相机拍摄，识别为{result['dominant_emotion']}",
                source_type='camera'
            )

            share_card = EmotionFilterGenerator.generate_share_card(
                result['emotion_type'],
                result['emotion_score'],
                request.user.username
            )

            # 使用 safe=False 允许非字典类型，但这里数据都是安全的
            return JsonResponse({
                'success': True,
                'analysis': {
                    'dominant_emotion': result['dominant_emotion'],
                    'emotion_score': float(result['emotion_score']),  # 确保是 float
                    'emotion_type': result['emotion_type'],
                    'confidence': float(result['confidence'])
                },
                'share_card': share_card,
                'record_id': record.id
            })

        return JsonResponse({'success': False, 'error': result.get('error', '分析失败')})

    except Exception as e:
        logger.error(f"情绪相机分析失败: {e}")
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@csrf_exempt
@require_http_methods(["POST"])
def save_to_diary(request):
    """保存情绪瞬间到心情日记"""
    try:
        data = json.loads(request.body)

        mood = data.get('mood', 'calm')
        content = data.get('content', '')
        emotion_type = data.get('emotion_type', 'neutral')
        emotion_score = data.get('emotion_score', 0.5)

        # 创建日记
        diary = MoodDiary.objects.create(
            user=request.user,
            mood=mood,
            content=content,
            emotion_score=emotion_score,
            keywords=[emotion_type, '情绪相机'],
            is_public=False
        )

        return JsonResponse({'success': True, 'diary_id': diary.id})

    except Exception as e:
        logger.error(f"保存日记失败: {e}")
        return JsonResponse({'success': False, 'error': str(e)})