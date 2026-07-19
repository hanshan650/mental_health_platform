# emotion/services/danger_detector.py
import logging
import re
from ..models import DangerWord
from django.core.cache import cache

logger = logging.getLogger(__name__)

class DangerDetector:
    """危险词检测服务"""
    
    # 缓存键
    CACHE_KEY = 'danger_words_list'
    CACHE_TIMEOUT = 3600  # 1小时
    
    @staticmethod
    def get_danger_words():
        """
        获取危险词列表（带缓存）
        返回: [{'word': '自杀', 'level': '高'}, ...]
        """
        # 尝试从缓存获取
        danger_words = cache.get(DangerDetector.CACHE_KEY)
        
        if danger_words is None:
            # 从数据库获取
            words = DangerWord.objects.filter(is_active=True).values('word', 'level', 'category')
            danger_words = list(words)
            
            # 存入缓存
            cache.set(DangerDetector.CACHE_KEY, danger_words, DangerDetector.CACHE_TIMEOUT)
        
        return danger_words
    
    @staticmethod
    def detect(text):
        """
        检测文本中的危险词
        返回: {
            'has_danger': True,
            'words': ['自杀', '抑郁'],
            'details': [{'word': '自杀', 'level': '高', 'position': 5}],
            'count': 2,
            'max_level': '高'
        }
        """
        if not text or not text.strip():
            return {
                'has_danger': False,
                'words': [],
                'details': [],
                'count': 0,
                'max_level': None
            }
        
        try:
            danger_words = DangerDetector.get_danger_words()
            if not danger_words:
                return {
                    'has_danger': False,
                    'words': [],
                    'details': [],
                    'count': 0,
                    'max_level': None
                }
            
            detected = []
            level_priority = {'紧急': 4, '高': 3, '中': 2, '低': 1}
            max_level_value = 0
            max_level = None
            
            for word_info in danger_words:
                word = word_info['word']
                level = word_info['level']
                
                # 查找所有出现位置
                positions = [m.start() for m in re.finditer(word, text)]
                
                if positions:
                    detected.append({
                        'word': word,
                        'level': level,
                        'category': word_info.get('category', '其他'),
                        'count': len(positions),
                        'positions': positions[:5]  # 只记录前5个位置
                    })
                    
                    # 更新最高危险等级
                    if level_priority.get(level, 0) > max_level_value:
                        max_level_value = level_priority.get(level, 0)
                        max_level = level
            
            return {
                'has_danger': len(detected) > 0,
                'words': [d['word'] for d in detected],
                'details': detected,
                'count': sum(d['count'] for d in detected),
                'max_level': max_level,
                'level_value': max_level_value
            }
            
        except Exception as e:
            logger.error(f"危险词检测失败: {e}")
            return {
                'has_danger': False,
                'words': [],
                'details': [],
                'count': 0,
                'max_level': None,
                'error': str(e)
            }
    
    @staticmethod
    def get_risk_level(danger_result):
        """
        根据危险词检测结果获取风险等级
        """
        if not danger_result['has_danger']:
            return '低'
        
        max_level = danger_result['max_level']
        count = danger_result['count']
        
        if max_level == '紧急' or (max_level == '高' and count >= 3):
            return '高'
        elif max_level == '高' or (max_level == '中' and count >= 3):
            return '中'
        else:
            return '低'
    
    @staticmethod
    def clear_cache():
        """清除缓存（在添加/修改危险词后调用）"""
        cache.delete(DangerDetector.CACHE_KEY)