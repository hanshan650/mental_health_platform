# emotion/services/camera_service.py

import cv2
import numpy as np
import base64
import uuid
import os
import logging
from deepface import DeepFace
from django.core.files.base import ContentFile
from django.utils import timezone

logger = logging.getLogger(__name__)


class EmotionCameraService:
    """情绪相机服务"""

    @staticmethod
    def analyze_emotion_from_image(image_file):
        """从上传的图片文件分析情绪"""
        try:
            # 保存临时文件
            temp_path = EmotionCameraService._save_temp_image(image_file)

            result = DeepFace.analyze(
                img_path=temp_path,
                actions=['emotion'],
                enforce_detection=False,
                detector_backend='opencv'
            )

            EmotionCameraService._cleanup_temp_file(temp_path)

            if result and len(result) > 0:
                analysis = result[0]
                emotions = analysis.get('emotion', {})
                dominant = analysis.get('dominant_emotion', 'neutral')

                # 转换 numpy 类型为 Python 原生类型
                emotion_score = float(emotions.get(dominant, 0)) / 100.0

                emotion_type_map = {
                    'happy': 'joy', 'sad': 'sadness', 'angry': 'anger',
                    'fear': 'fear', 'surprise': 'joy', 'neutral': 'neutral',
                    'disgust': 'negative'
                }

                # 计算置信度，转换为 float
                confidence = float(max(emotions.values())) / 100.0 if emotions else 0.8

                return {
                    'success': True,
                    'dominant_emotion': str(dominant),  # 确保是字符串
                    'emotion_score': round(emotion_score, 2),  # 已经是 float
                    'emotion_type': str(emotion_type_map.get(dominant, 'neutral')),
                    'confidence': round(confidence, 2)
                }

            return {'success': False, 'error': '未检测到人脸'}

        except Exception as e:
            logger.error(f"情绪分析失败: {e}")
            return {'success': False, 'error': str(e)}

    @staticmethod
    def _save_temp_image(image_file):
        ext = os.path.splitext(image_file.name)[1] or '.jpg'
        temp_filename = f'temp_emotion_{uuid.uuid4().hex}{ext}'
        temp_path = os.path.join('C:\\Windows\\Temp', temp_filename)
        with open(temp_path, 'wb') as f:
            for chunk in image_file.chunks():
                f.write(chunk)
        return temp_path

    @staticmethod
    def _cleanup_temp_file(file_path):
        if os.path.exists(file_path):
            os.remove(file_path)


class EmotionFilterGenerator:
    """情绪滤镜生成器"""

    EMOTION_CONFIG = {
        'happy': {'emoji': '😊', 'gradient': 'linear-gradient(135deg, #FFD700, #FFA500)',
                  'quote': '今天的心情像阳光一样灿烂', 'chinese_name': '开心'},
        'joy': {'emoji': '😄', 'gradient': 'linear-gradient(135deg, #FFD700, #FFA500)', 'quote': '快乐要记录下来',
                'chinese_name': '快乐'},
        'sad': {'emoji': '😢', 'gradient': 'linear-gradient(135deg, #5C6BC0, #3949AB)',
                'quote': '让树洞陪着你度过这一刻', 'chinese_name': '难过'},
        'sadness': {'emoji': '😢', 'gradient': 'linear-gradient(135deg, #5C6BC0, #3949AB)',
                    'quote': '允许自己难过，树洞陪着你', 'chinese_name': '悲伤'},
        'angry': {'emoji': '😠', 'gradient': 'linear-gradient(135deg, #EF5350, #C62828)',
                  'quote': '深呼吸，树洞在这里听你说', 'chinese_name': '生气'},
        'fear': {'emoji': '😨', 'gradient': 'linear-gradient(135deg, #7E57C2, #5E35B1)',
                 'quote': '别怕，树洞会一直陪着你', 'chinese_name': '害怕'},
        'neutral': {'emoji': '😐', 'gradient': 'linear-gradient(135deg, #BDBDBD, #9E9E9E)',
                    'quote': '平静的一天，也是美好的一天', 'chinese_name': '平静'},
        'anxiety': {'emoji': '😰', 'gradient': 'linear-gradient(135deg, #66BB6A, #43A047)',
                    'quote': '试试深呼吸，树洞在这里', 'chinese_name': '焦虑'}
    }

    @classmethod
    def generate_share_card(cls, emotion_type, emotion_score, user_name=None):
        # 处理 emotion_type 可能为 None 的情况
        if not emotion_type:
            emotion_type = 'neutral'

        config = cls.EMOTION_CONFIG.get(emotion_type, cls.EMOTION_CONFIG['neutral'])

        return {
            'emoji': config['emoji'],
            'gradient': config['gradient'],
            'quote': config['quote'],
            'emotion_label': config['chinese_name'],
            'emotion_score': float(emotion_score),  # 确保是 float
            'timestamp': timezone.now().strftime('%Y-%m-%d %H:%M')
        }