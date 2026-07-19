# emotion/services/keyword_extractor.py
import jieba
import jieba.analyse
import logging
from collections import Counter
from ..utils.preprocess import TextPreprocessor

logger = logging.getLogger(__name__)

class KeywordExtractor:
    """关键词提取服务"""
    
    @staticmethod
    def extract(text, topK=10, with_weight=False):
        """
        提取关键词
        with_weight=True 时返回带权重的列表
        """
        if not text or not text.strip():
            return [] if not with_weight else {}
        
        try:
            # 清洗文本
            cleaned_text = TextPreprocessor.clean_text(text)
            
            # 使用TF-IDF提取关键词
            keywords = jieba.analyse.extract_tags(
                cleaned_text, 
                topK=topK,
                withWeight=with_weight,
                allowPOS=('n', 'v', 'a', 'd')  # 名词、动词、形容词、副词
            )
            
            if with_weight:
                # 转换为字典
                return {kw: round(weight, 4) for kw, weight in keywords}
            else:
                return keywords
                
        except Exception as e:
            logger.error(f"关键词提取失败: {e}")
            return [] if not with_weight else {}
    
    @staticmethod
    def extract_with_pos(text, topK=10):
        """
        提取关键词并标注词性
        返回: [{'word': '压力', 'pos': 'n', 'weight': 0.8}, ...]
        """
        if not text:
            return []
        
        try:
            # 先提取关键词
            keywords = KeywordExtractor.extract(text, topK=topK*2, with_weight=True)
            
            # 分词获取词性
            words_with_pos = TextPreprocessor.segment_words(text, with_pos=True)
            pos_dict = {word: pos for word, pos in words_with_pos}
            
            # 组合结果
            result = []
            for word, weight in keywords.items():
                if word in pos_dict:
                    result.append({
                        'word': word,
                        'pos': pos_dict[word],
                        'weight': weight
                    })
                elif len(result) < topK:
                    result.append({
                        'word': word,
                        'pos': '未知',
                        'weight': weight
                    })
            
            return result[:topK]
            
        except Exception as e:
            logger.error(f"带词性的关键词提取失败: {e}")
            return []
    
    @staticmethod
    def get_word_cloud_data(texts, topK=50):
        """
        从多个文本中生成词云数据
        texts: 文本列表
        返回: [{'word': '压力', 'count': 10}, ...]
        """
        if not texts:
            return []
        
        try:
            # 合并所有文本
            combined_text = ' '.join(texts)
            
            # 提取关键词和权重
            keywords = KeywordExtractor.extract(combined_text, topK=topK, with_weight=True)
            
            # 转换为词云格式
            word_cloud = []
            for word, weight in keywords.items():
                # 权重转换为整数计数（用于词云）
                count = int(weight * 100)
                word_cloud.append({
                    'word': word,
                    'count': count,
                    'weight': weight
                })
            
            return word_cloud
            
        except Exception as e:
            logger.error(f"词云数据生成失败: {e}")
            return []