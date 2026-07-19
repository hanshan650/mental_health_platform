# emotion/services/__init__.py
from .sentiment_analyzer import SentimentAnalyzer
from .emotion_classifier import EmotionClassifier
from .keyword_extractor import KeywordExtractor
from .trend_analyzer import TrendAnalyzer

# 综合情绪分析器
class EmotionAnalyzer:
    """综合情绪分析器"""
    
    @staticmethod
    def analyze_full(text, user=None, save_record=False, source_type='assessment', source_id=''):
        """
        完整分析文本
        返回所有分析结果
        """
        if not text:
            return None
        
        # 1. 情感分析
        sentiment = SentimentAnalyzer.analyze(text)
        
        # 2. 情绪分类
        emotion = EmotionClassifier.classify(text)
        
        # 3. 关键词提取
        keywords = KeywordExtractor.extract(text, topK=10)
        
        # 组合结果
        result = {
            'text_preview': text[:100],
            'text_length': len(text),
            'sentiment': sentiment,
            'emotion': emotion,
            'keywords': keywords,
            # 用情绪分数代替危险词判断
            'needs_attention': sentiment['score'] < 0.3 or emotion.get('intensity', 0) > 0.8
        }
        
        # 如果需要保存到数据库
        if save_record and user:
            from ..models import EmotionRecord
            
            record = EmotionRecord.objects.create(
                user=user,
                emotion_type=emotion['primary_emotion'],
                emotion_score=sentiment['score'],
                sentiment_score=sentiment['score'],
                confidence=min(sentiment['confidence'], emotion.get('confidence', 0.5)),
                emotions_detail=emotion.get('emotion_scores', {}),
                keywords=keywords,
                source_text=text[:500],
                source_type=source_type,
                source_id=source_id
            )
            result['record_id'] = record.id
        
        return result