# emotion/services/trend_analyzer.py
import numpy as np
from datetime import timedelta, datetime
from django.db.models import Count, Avg, Q
from django.utils import timezone
from ..models import EmotionRecord, EmotionStats
import logging

logger = logging.getLogger(__name__)

class TrendAnalyzer:
    """趋势分析服务"""
    
    @staticmethod
    def get_user_trend(user, days=30):
        """
        获取用户情绪趋势
        返回: {
            'dates': ['2024-01-01', ...],
            'scores': [0.6, 0.7, ...],
            'danger_counts': [0, 1, ...],
            'avg_score': 0.65,
            'trend': '上升',
            'volatility': 0.1,
            'total_records': 30,
            'total_danger': 2
        }
        """
        try:
            end_date = timezone.now()
            start_date = end_date - timedelta(days=days)
            
            # 按天分组统计
            records = EmotionRecord.objects.filter(
                user=user,
                created_at__gte=start_date,
                created_at__lte=end_date
            ).extra({
                'date': "DATE(created_at)"
            }).values('date').annotate(
                avg_score=Avg('sentiment_score'),
                count=Count('id'),
                danger_count=Count('id', filter=Q(has_danger_words=True))
            ).order_by('date')
            
            # 转换为图表数据
            dates = []
            scores = []
            danger_counts = []
            
            # 生成完整的日期范围（补全缺失的日期）
            current_date = start_date.date()
            end_date_date = end_date.date()
            
            record_dict = {r['date']: r for r in records}
            
            while current_date <= end_date_date:
                date_str = current_date.strftime('%Y-%m-%d')
                dates.append(date_str)
                
                if current_date in record_dict:
                    record = record_dict[current_date]
                    scores.append(round(float(record['avg_score']), 3))
                    danger_counts.append(record['danger_count'])
                else:
                    # 没有数据的日期用None表示
                    scores.append(None)
                    danger_counts.append(0)
                
                current_date += timedelta(days=1)
            
            # 过滤掉None值用于计算统计
            valid_scores = [s for s in scores if s is not None]
            
            if valid_scores:
                avg_score = sum(valid_scores) / len(valid_scores)
                first_score = valid_scores[0] if valid_scores else 0.5
                last_score = valid_scores[-1] if valid_scores else 0.5
                change = last_score - first_score
                
                if change > 0.1:
                    trend = '上升'
                elif change < -0.1:
                    trend = '下降'
                else:
                    trend = '平稳'
                
                volatility = np.std(valid_scores) if len(valid_scores) > 1 else 0
            else:
                avg_score = 0.5
                trend = '数据不足'
                volatility = 0
            
            return {
                'dates': dates,
                'scores': scores,
                'danger_counts': danger_counts,
                'avg_score': round(avg_score, 3),
                'trend': trend,
                'volatility': round(float(volatility), 3),
                'total_records': len(records),
                'total_danger': sum(danger_counts)
            }
            
        except Exception as e:
            logger.error(f"获取用户趋势失败: {e}")
            return {
                'dates': [],
                'scores': [],
                'danger_counts': [],
                'avg_score': 0.5,
                'trend': '错误',
                'volatility': 0,
                'total_records': 0,
                'total_danger': 0,
                'error': str(e)
            }
    
    @staticmethod
    def get_emotion_distribution(user, days=30):
        """
        获取用户情绪分布
        """
        try:
            end_date = timezone.now()
            start_date = end_date - timedelta(days=days)
            
            records = EmotionRecord.objects.filter(
                user=user,
                created_at__gte=start_date
            ).values('emotion_type').annotate(
                count=Count('id')
            ).order_by('-count')
            
            total = sum(r['count'] for r in records)
            distribution = []
            
            for r in records:
                distribution.append({
                    'emotion': r['emotion_type'],
                    'emotion_display': dict(EmotionRecord.EMOTION_CHOICES).get(r['emotion_type'], r['emotion_type']),
                    'count': r['count'],
                    'percentage': round(r['count'] / total * 100, 1) if total > 0 else 0
                })
            
            return {
                'distribution': distribution,
                'total': total
            }
            
        except Exception as e:
            logger.error(f"获取情绪分布失败: {e}")
            return {'distribution': [], 'total': 0}
    
    @staticmethod
    def update_user_stats(user):
        """
        更新用户的情绪统计缓存
        """
        try:
            # 获取各时间段的趋势
            trend_7d = TrendAnalyzer.get_user_trend(user, days=7)
            trend_30d = TrendAnalyzer.get_user_trend(user, days=30)
            trend_90d = TrendAnalyzer.get_user_trend(user, days=90)
            
            # 获取情绪分布
            distribution = TrendAnalyzer.get_emotion_distribution(user, days=30)
            
            # 确定主导情绪
            dominant_emotion = '中性'
            if distribution['distribution']:
                dominant_emotion = distribution['distribution'][0]['emotion']
            
            # 获取或创建统计记录
            stats, created = EmotionStats.objects.get_or_create(user=user)
            
            # 更新数据
            stats.avg_score_7d = trend_7d['avg_score']
            stats.avg_score_30d = trend_30d['avg_score']
            stats.avg_score_90d = trend_90d['avg_score']
            stats.trend_7d = trend_7d['trend']
            stats.trend_30d = trend_30d['trend']
            stats.volatility = trend_30d['volatility']
            stats.dominant_emotion = dominant_emotion
            stats.danger_word_count_7d = trend_7d['total_danger']
            stats.danger_word_count_30d = trend_30d['total_danger']
            stats.total_records = EmotionRecord.objects.filter(user=user).count()
            
            # 保存情绪分布
            stats.emotion_distribution = distribution
            
            # 计算风险等级
            if trend_30d['avg_score'] < 0.3 or trend_30d['total_danger'] > 5:
                stats.risk_level = '高'
            elif trend_30d['avg_score'] < 0.5 or trend_30d['total_danger'] > 2:
                stats.risk_level = '中'
            else:
                stats.risk_level = '低'
            
            stats.save()
            
            return stats
            
        except Exception as e:
            logger.error(f"更新用户统计失败: {e}")
            return None
    
    @staticmethod
    def compare_with_group(user, group_users=None):
        """
        与群体比较
        """
        try:
            # 获取用户平均分
            user_stats = TrendAnalyzer.get_user_trend(user, days=30)
            user_avg = user_stats['avg_score']
            
            # 获取群体平均分
            if group_users:
                group_records = EmotionRecord.objects.filter(
                    user__in=group_users
                ).aggregate(avg=Avg('sentiment_score'))
                group_avg = group_records['avg'] or 0.5
            else:
                # 所有用户平均
                group_avg = EmotionRecord.objects.aggregate(
                    avg=Avg('sentiment_score')
                )['avg'] or 0.5
            
            # 计算百分位
            all_users_avg = EmotionRecord.objects.values('user').annotate(
                avg_score=Avg('sentiment_score')
            ).values_list('avg_score', flat=True)
            
            lower_count = sum(1 for score in all_users_avg if score < user_avg)
            percentile = (lower_count / len(all_users_avg)) * 100 if all_users_avg else 50
            
            return {
                'user_avg': round(user_avg, 3),
                'group_avg': round(group_avg, 3),
                'difference': round(user_avg - group_avg, 3),
                'percentile': round(percentile, 1),
                'better_than': round(100 - percentile, 1)
            }
            
        except Exception as e:
            logger.error(f"群体比较失败: {e}")
            return {
                'user_avg': 0.5,
                'group_avg': 0.5,
                'difference': 0,
                'percentile': 50,
                'better_than': 50
            }