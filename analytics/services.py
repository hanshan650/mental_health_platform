import json
import logging
from datetime import datetime, timedelta
from django.db.models import Avg, Max, Min, Count, Q
from django.utils import timezone
from collections import Counter
import numpy as np

from .models import WeeklyReport, EmotionHeatmap
from emotion.models import EmotionRecord
from assessments.models import AssessmentSession
from chatbot.models import ChatSession

logger = logging.getLogger(__name__)

class EmotionHeatmapService:
    """情绪热力图服务 - 近30天版"""
    
    @staticmethod
    def generate_heatmap_data(user, days=30):
        """
        生成用户近N天的情绪热力图数据
        默认30天
        """
        from django.utils import timezone
        from datetime import timedelta, datetime
        from django.db.models import Avg, Count, Max
        import pytz
    
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days-1)
    
        print(f"查询日期范围: {start_date} 到 {end_date}")
    
        # 构建日期范围的 datetime 对象
        start_datetime = datetime(start_date.year, start_date.month, start_date.day, 0, 0, 0)
        end_datetime = datetime(end_date.year, end_date.month, end_date.day, 23, 59, 59)
    
        # 添加时区
        start_datetime = timezone.make_aware(start_datetime)
        end_datetime = timezone.make_aware(end_datetime)
    
        print(f"查询时间范围: {start_datetime} 到 {end_datetime}")
    
        # 获取日期范围内的情绪数据 - 使用 datetime 范围查询
        daily_data = EmotionRecord.objects.filter(
            user=user,
            created_at__gte=start_datetime,
            created_at__lte=end_datetime
        ).extra({
            'date': "DATE(created_at)"
        }).values('date').annotate(
            avg_score=Avg('sentiment_score'),
            count=Count('id'),
            dominant_emotion=Max('emotion_type'),
        ).order_by('date')
    
        print(f"查询到 {len(daily_data)} 天有数据")
    
        # 转换为热力图格式
        data_map = {}
        for item in daily_data:
           date_str = item['date'].strftime('%Y-%m-%d')
           data_map[date_str] = {
               'score': round(item['avg_score'], 2) if item['avg_score'] else 0,
               'count': item['count'],
              'dominant_emotion': item['dominant_emotion'] or 'neutral',
          }
        print(f"日期 {date_str}: 分数 {data_map[date_str]['score']}, 记录数 {item['count']}")
    
         # 生成连续N天的数据
        heatmap_data = []
        current_date = start_date
        while current_date <= end_date:
            date_str = current_date.strftime('%Y-%m-%d')
            if date_str in data_map:
                heatmap_data.append({
                    'date': date_str,
                    'score': data_map[date_str]['score'],
                    'count': data_map[date_str]['count'],
                    'dominant_emotion': data_map[date_str]['dominant_emotion'],
                   'has_data': True
                })
            else:
                heatmap_data.append({
                    'date': date_str,
                    'score': 0,
                    'count': 0,
                    'dominant_emotion': 'neutral',
                    'has_data': False
                })
            current_date += timedelta(days=1)
    
        # 计算统计信息
        valid_data = [d for d in heatmap_data if d['has_data']]
        total_days = len(valid_data)
    
        if total_days > 0:
            avg_score = sum(d['score'] for d in valid_data) / total_days
            good_days = sum(1 for d in valid_data if d['score'] > 0.6)
            bad_days = sum(1 for d in valid_data if d['score'] < 0.4)
        else:
            avg_score = 0
            good_days = 0
            bad_days = 0
    
        result = {
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': end_date.strftime('%Y-%m-%d'),
            'data': heatmap_data,
            'total_days': total_days,
            'avg_score': round(avg_score, 2),
            'good_days': good_days,
            'bad_days': bad_days
        }
    
        print(f"返回结果: 总天数 {total_days}, 平均分 {avg_score}")
        return result
        

    
    @staticmethod
    def update_daily_heatmap(user, date=None):
        """
        更新某一天的热力图数据
        """
        if not date:
            date = timezone.now().date()
        
        # 获取当天的情绪记录
        records = EmotionRecord.objects.filter(
            user=user,
            created_at__date=date
        )
        
        if not records.exists():
            # 如果没有记录，删除当天的热力图数据（如果存在）
            EmotionHeatmap.objects.filter(user=user, date=date).delete()
            return None
        
        # 计算平均分
        avg_score = records.aggregate(Avg('sentiment_score'))['sentiment_score__avg']
        
        # 找出主导情绪
        emotions = records.values_list('emotion_type', flat=True)
        dominant = Counter(emotions).most_common(1)[0][0] if emotions else 'neutral'
        
        # 是否有危险词
        has_danger = records.filter(has_danger_words=True).exists()
        
        # 更新或创建
        heatmap, created = EmotionHeatmap.objects.update_or_create(
            user=user,
            date=date,
            defaults={
                'avg_score': avg_score,
                'record_count': records.count(),
                'dominant_emotion': dominant,
                'has_danger': has_danger
            }
        )
        
        return heatmap


class WeeklyReportService:
    """情绪周报服务"""
    
    @staticmethod
    def generate_report(user, date=None):
        """
        生成用户某周的情绪周报
        """
        if not date:
            date = timezone.now().date()
        
        # 计算本周的开始和结束
        start_of_week = date - timedelta(days=date.weekday())
        end_of_week = start_of_week + timedelta(days=6)
        
        # 获取周数
        week_number = date.isocalendar()[1]
        
        # 检查是否已存在
        existing = WeeklyReport.objects.filter(
            user=user,
            week_number=week_number,
            start_date=start_of_week
        ).first()
        
        if existing:
            return existing
        
        # 获取本周的情绪记录
        emotion_records = EmotionRecord.objects.filter(
            user=user,
            created_at__date__gte=start_of_week,
            created_at__date__lte=end_of_week
        )
        
        # 获取本周的评估记录
        assessments = AssessmentSession.objects.filter(
            user=user,
            created_at__date__gte=start_of_week,
            created_at__date__lte=end_of_week
        )
        
        # 获取本周的聊天记录
        chats = ChatSession.objects.filter(
            user=user,
            created_at__date__gte=start_of_week,
            created_at__date__lte=end_of_week
        )
        
        # 如果没有数据，返回None
        if not emotion_records.exists() and not assessments.exists():
            return None
        
        # 统计情绪数据
        emotion_stats = emotion_records.aggregate(
            avg=Avg('sentiment_score'),
            max=Max('sentiment_score'),
            min=Min('sentiment_score')
        )
        
        # 计算波动性
        scores = list(emotion_records.values_list('sentiment_score', flat=True))
        volatility = np.std(scores) if len(scores) > 1 else 0
        
        # 情绪分布
        emotions = emotion_records.values_list('emotion_type', flat=True)
        emotion_dist = dict(Counter(emotions))
        
        # 关键词提取
        all_keywords = []
        for record in emotion_records:
            all_keywords.extend(record.keywords)
        top_keywords = [k for k, _ in Counter(all_keywords).most_common(10)]
        
        # 生成AI总结和建议
        summary, suggestion = WeeklyReportService._generate_ai_content(
            user, emotion_stats, volatility, emotion_dist, top_keywords
        )
        
        # 创建周报
        report = WeeklyReport.objects.create(
            user=user,
            start_date=start_of_week,
            end_date=end_of_week,
            week_number=week_number,
            avg_emotion_score=emotion_stats['avg'] or 0.5,
            max_emotion_score=emotion_stats['max'] or 0.5,
            min_emotion_score=emotion_stats['min'] or 0.5,
            emotion_volatility=volatility,
            emotion_distribution=emotion_dist,
            top_keywords=top_keywords,
            total_records=emotion_records.count(),
            assessment_count=assessments.count(),
            chat_count=chats.count(),
            summary=summary,
            suggestion=suggestion
        )
        
        return report
    
    @staticmethod
    def _generate_ai_content(user, stats, volatility, emotion_dist, keywords):
        """
        生成AI周报内容（不用真实AI，用模板）
        """
        avg_score = stats['avg'] or 0.5
        
        # 根据平均分生成总结
        if avg_score < 0.3:
            summary = f"这周你的情绪有些低落，平均分只有{avg_score:.2f}。你提到了最多的关键词是：{', '.join(keywords[:3])}。或许这些是让你感到压力的原因。"
            suggestion = "下周可以尝试：每天给自己10分钟的放松时间，记录三件开心的小事，多和朋友聊聊天。"
        elif avg_score < 0.5:
            summary = f"这周你的情绪处于平稳状态，平均分{avg_score:.2f}。情绪波动{volatility:.2f}，整体比较稳定。关键词：{', '.join(keywords[:3])}。"
            suggestion = "继续保持良好的状态，可以试试新的放松方式，比如冥想或轻运动。"
        elif avg_score < 0.7:
            summary = f"这周你的情绪不错，平均分达到{avg_score:.2f}！最高分{stats['max']:.2f}，看来有让你特别开心的事情。"
            suggestion = "保持这份好心情，也可以分享你的快乐到社区，给他人带来正能量。"
        else:
            summary = f"太棒了！这周你的情绪非常好，平均分高达{avg_score:.2f}！看来你找到了让自己开心的方法。"
            suggestion = "继续保持！你也可以在社区分享你的快乐经验，帮助更多人。"
        
        # 添加波动性说明
        if volatility > 0.2:
            summary += f" 这周你的情绪波动较大({volatility:.2f})，可能经历了一些起伏。"
        
        # 添加危险词提醒
        # 这里需要获取是否有危险词，暂时省略
        
        return summary, suggestion
    
    @staticmethod
    def get_recent_reports(user, limit=4):
        """
        获取用户最近的周报
        """
        return WeeklyReport.objects.filter(user=user).order_by('-end_date')[:limit]