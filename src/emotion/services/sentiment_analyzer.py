# emotion/services/sentiment_analyzer.py
import logging
from snownlp import SnowNLP
from ..utils.preprocess import TextPreprocessor

logger = logging.getLogger(__name__)

class SentimentAnalyzer:
    """情感评分服务"""
    
    @staticmethod
    def analyze(text):
        """
        分析文本情感
        返回: {'score': 0.5, 'label': '中性', 'confidence': 0.8}
        """
        if not text or not text.strip():
            return {
                'score': 0.5,
                'label': '中性',
                'confidence': 0,
                'details': {}
            }
        
        try:
            # 清洗文本
            cleaned_text = TextPreprocessor.clean_text(text)
            
            # 使用SnowNLP分析
            s = SnowNLP(cleaned_text)
            score = s.sentiments  # 0-1
            
            # 确定情感标签
            if score < 0.3:
                label = '消极'
                confidence = 0.7 + (0.3 - score)  # 越极端置信度越高
            elif score < 0.6:
                label = '中性'
                confidence = 0.6
            else:
                label = '积极'
                confidence = 0.7 + (score - 0.6)
            
            # 分句分析（用于详情）
            sentences = TextPreprocessor.get_sentences(cleaned_text)
            details = {}
            
            for i, sentence in enumerate(sentences[:5]):  # 只分析前5句
                if sentence:
                    s_sentence = SnowNLP(sentence)
                    details[f'sentence_{i}'] = {
                        'text': sentence[:30],
                        'score': round(s_sentence.sentiments, 3)
                    }
            
            return {
                'score': round(score, 3),
                'label': label,
                'confidence': round(min(confidence, 0.95), 3),
                'details': details
            }
            
        except Exception as e:
            logger.error(f"情感分析失败: {e}")
            return {
                'score': 0.5,
                'label': '中性',
                'confidence': 0,
                'details': {},
                'error': str(e)
            }
    
    @staticmethod
    def analyze_batch(texts):
        """批量分析"""
        results = []
        for text in texts:
            results.append(SentimentAnalyzer.analyze(text))
        return results
    
    @staticmethod
    def get_sentiment_trend(history_scores):
        """
        分析情感趋势
        history_scores: 历史分数列表
        """
        if len(history_scores) < 2:
            return {
                'trend': '数据不足',
                'change': 0,
                'volatility': 0
            }
        
        import numpy as np
        
        scores = np.array(history_scores)
        first_score = scores[0]
        last_score = scores[-1]
        change = last_score - first_score
        
        # 计算波动性（标准差）
        volatility = np.std(scores)
        
        # 判断趋势
        if change > 0.1:
            trend = '上升'
        elif change < -0.1:
            trend = '下降'
        else:
            trend = '平稳'
        
        return {
            'trend': trend,
            'change': round(change, 3),
            'volatility': round(volatility, 3),
            'max': round(float(np.max(scores)), 3),
            'min': round(float(np.min(scores)), 3),
            'avg': round(float(np.mean(scores)), 3)
        }