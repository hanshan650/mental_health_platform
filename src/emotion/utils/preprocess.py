# emotion/utils/preprocess.py
import re
import jieba
import jieba.posseg as pseg

class TextPreprocessor:
    """文本预处理工具"""
    
    @staticmethod
    def clean_text(text):
        """清洗文本"""
        if not text:
            return ""
        
        # 去除多余空格和换行
        text = re.sub(r'\s+', ' ', text)
        
        # 去除特殊字符（保留中文、英文、数字和基本标点）
        text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s\.,!?;:，。！？；：]', '', text)
        
        return text.strip()
    
    @staticmethod
    def segment_words(text, with_pos=False):
        """分词"""
        if not text:
            return [] if not with_pos else []
        
        if with_pos:
            # 返回带词性的分词结果
            words = pseg.cut(text)
            return [(word.word, word.flag) for word in words]
        else:
            # 只返回词语
            return list(jieba.cut(text))
    
    @staticmethod
    def remove_stopwords(words, stopwords=None):
        """去除停用词"""
        if not words:
            return []
        
        # 默认停用词
        default_stopwords = {'的', '了', '在', '是', '我', '你', '他', '她', '它',
                            '这', '那', '和', '与', '就', '都', '而', '及', '也'}
        
        stopwords = stopwords or default_stopwords
        
        if isinstance(words[0], tuple):
            # 带词性的情况
            return [(w, pos) for w, pos in words if w not in stopwords and len(w) > 1]
        else:
            # 纯词语的情况
            return [w for w in words if w not in stopwords and len(w) > 1]
    
    @staticmethod
    def get_sentences(text):
        """分句"""
        if not text:
            return []
        
        # 按标点符号分句
        sentences = re.split('[。！？!?]', text)
        return [s.strip() for s in sentences if s.strip()]