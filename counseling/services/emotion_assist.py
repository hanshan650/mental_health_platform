# counseling/services/emotion_assist.py

import cv2
import numpy as np
import base64
from deepface import DeepFace
import logging

logger = logging.getLogger(__name__)

class EmotionAssistService:
    """情绪分析服务"""
    
    @staticmethod
    def analyze_frame_emotion(frame_base64):
        """分析视频帧中的情绪"""
        try:
            # 解码base64图片
            if ',' in frame_base64:
                frame_base64 = frame_base64.split(',')[1]
            
            img_data = base64.b64decode(frame_base64)
            nparr = np.frombuffer(img_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if frame is None:
                return {'success': False, 'error': '图片解码失败'}
            
            # DeepFace分析
            result = DeepFace.analyze(
                img_path=frame,
                actions=['emotion'],
                enforce_detection=False,
                detector_backend='opencv'
            )
            
            if result and len(result) > 0:
                analysis = result[0]
                emotions = analysis.get('emotion', {})
                dominant = analysis.get('dominant_emotion', 'neutral')
                
                # 情绪分数映射（0-1）
                emotion_score_map = {
                    'happy': 0.85,
                    'surprise': 0.75,
                    'neutral': 0.50,
                    'fear': 0.35,
                    'sad': 0.25,
                    'angry': 0.20,
                    'disgust': 0.15
                }
                emotion_score = emotion_score_map.get(dominant, 0.5)
                
                # 情绪中文映射
                emotion_cn_map = {
                    'happy': '开心', 'sad': '难过', 'angry': '生气',
                    'fear': '害怕', 'surprise': '惊讶', 'neutral': '平静',
                    'disgust': '厌恶'
                }
                
                return {
                    'success': True,
                    'emotion': dominant,
                    'emotion_cn': emotion_cn_map.get(dominant, dominant),
                    'emotion_score': emotion_score,
                    'confidence': max(emotions.values()) / 100.0 if emotions else 0.8
                }
            
            return {'success': False, 'error': '未检测到人脸'}
            
        except Exception as e:
            logger.error(f"情绪分析失败: {e}")
            return {'success': False, 'error': str(e)}