# emotion/services/emotion_classifier.py
import logging
import re
from collections import Counter
from ..utils.preprocess import TextPreprocessor

logger = logging.getLogger(__name__)

class EmotionClassifier:
    """情绪分类服务"""
    
    # 情绪关键词库
    EMOTION_KEYWORDS = {
        '焦虑': [
            '焦虑', '紧张', '担心', '害怕', '恐慌', '不安', '烦躁',
            '心神不宁', '坐立不安', '忧心忡忡', '提心吊胆', '惊惶失措'
        ],
        '抑郁': [
            '抑郁', '绝望', '无助', '想死', '没意思', '空虚', '孤独',
            '低落', '消沉', '沮丧', '悲观', '无望', '活着没意思'
        ],
        '愤怒': [
            '愤怒', '生气', '恼火', '不爽', '可恶', '恨', '气死',
            '火大', '暴怒', '咬牙切齿', '忍无可忍', '怒不可遏'
        ],
        '快乐': [
            '快乐', '开心', '高兴', '幸福', '喜悦', '兴奋', '愉快',
            '欣喜', '欢欣', '舒畅', '满足', '甜蜜', '美好'
        ],
        '悲伤': [
            '悲伤', '难过', '伤心', '痛苦', '心碎', '哀伤', '悲痛',
            '凄惨', '心酸', '苦涩', '泪', '哭'
        ],
        '恐惧': [
            '恐惧', '害怕', '惊恐', '惊吓', '畏惧', '胆怯', '心悸',
            '心惊胆战', '魂不附体', '毛骨悚然'
        ],
        '平静': [
            '平静', '放松', '安逸', '舒适', '安心', '宁静', '淡定',
            '从容', '坦然', '平和', '安稳'
        ]
    }
    
    @staticmethod
    def classify(text):
        """
        对文本进行情绪分类
        返回: {
            'primary_emotion': '焦虑',
            'emotion_scores': {'焦虑': 0.8, '抑郁': 0.2},
            'intensity': 0.7,
            'details': {}
        }
        """
        if not text or not text.strip():
            return {
                'primary_emotion': '中性',
                'emotion_scores': {'中性': 1.0},
                'intensity': 0,
                'confidence': 0
            }
        
        try:
            # 清洗和分词
            cleaned_text = TextPreprocessor.clean_text(text)
            words = TextPreprocessor.segment_words(cleaned_text)
            words = TextPreprocessor.remove_stopwords(words)
            
            # 统计各情绪关键词出现次数
            emotion_counts = Counter()
            emotion_matches = {}  # 记录匹配的具体词语
            
            for emotion, keywords in EmotionClassifier.EMOTION_KEYWORDS.items():
                count = 0
                matches = []
                for keyword in keywords:
                    if keyword in cleaned_text:
                        # 计算关键词出现次数
                        keyword_count = len(re.findall(keyword, cleaned_text))
                        count += keyword_count
                        matches.extend([keyword] * keyword_count)
                if count > 0:
                    emotion_counts[emotion] = count
                    emotion_matches[emotion] = matches
            
            # 如果没有匹配到任何情绪，返回中性
            if not emotion_counts:
                return {
                    'primary_emotion': '中性',
                    'emotion_scores': {'中性': 1.0},
                    'intensity': 0,
                    'confidence': 0.5
                }
            
            # 计算各情绪得分（归一化）
            total_count = sum(emotion_counts.values())
            emotion_scores = {}
            for emotion, count in emotion_counts.items():
                emotion_scores[emotion] = round(count / total_count, 3)
            
            # 确定主要情绪
            primary_emotion = max(emotion_counts, key=emotion_counts.get)
            
            # 计算情绪强度（基于关键词密度）
            text_length = len(cleaned_text)
            intensity = min(total_count / (text_length / 10), 1.0) if text_length > 0 else 0
            
            # 计算置信度
            confidence = min(0.5 + intensity * 0.5, 0.95)
            
            return {
                'primary_emotion': primary_emotion,
                'emotion_scores': emotion_scores,
                'intensity': round(intensity, 3),
                'confidence': round(confidence, 3),
                'matches': emotion_matches
            }
            
        except Exception as e:
            logger.error(f"情绪分类失败: {e}")
            return {
                'primary_emotion': '中性',
                'emotion_scores': {'中性': 1.0},
                'intensity': 0,
                'confidence': 0,
                'error': str(e)
            }
    
    @staticmethod
    def get_emotion_distribution(emotion_records):
        """
        从多条记录中获取情绪分布
        emotion_records: 情绪记录列表
        """
        if not emotion_records:
            return {}
        
        emotion_counter = Counter()
        for record in emotion_records:
            if hasattr(record, 'emotion_type'):
                emotion_counter[record.emotion_type] += 1
        
        total = sum(emotion_counter.values())
        distribution = {}
        
        for emotion, count in emotion_counter.items():
            distribution[emotion] = round(count / total, 3)
        
        return distribution