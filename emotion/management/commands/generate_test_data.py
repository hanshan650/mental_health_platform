# emotion/management/commands/generate_test_data.py
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import datetime, timedelta
import random
import logging

from emotion.models import EmotionRecord
from assessments.models import AssessmentSession, AIQuestion, AIAnswer, AIEvaluation
from chatbot.models import ChatSession, ChatMessage

logger = logging.getLogger(__name__)

User = get_user_model()

class Command(BaseCommand):
    help = '生成测试用的情绪数据'

    def add_arguments(self, parser):
        parser.add_argument('--username', type=str, help='指定用户名')
        parser.add_argument('--days', type=int, default=30, help='生成多少天的数据')
        parser.add_argument('--clear', action='store_true', help='清除现有数据')

    def handle(self, *args, **options):
        username = options.get('username')
        days = options.get('days', 30)
        clear = options.get('clear', False)
        
        if username:
            users = User.objects.filter(username=username)
        else:
            users = User.objects.all()
        
        if not users.exists():
            self.stdout.write(self.style.ERROR('没有找到用户'))
            return
        
        for user in users:
            self.stdout.write(f"\n正在为用户 {user.username} 生成数据...")
            
            if clear:
                self.clear_user_data(user)
            
            self.generate_emotion_records(user, days)
            self.generate_assessments(user, days)
            self.generate_chat_sessions(user, days)
            
            self.stdout.write(self.style.SUCCESS(f'用户 {user.username} 数据生成完成！'))

    def clear_user_data(self, user):
        """清除用户现有数据"""
        EmotionRecord.objects.filter(user=user).delete()
        AssessmentSession.objects.filter(user=user).delete()
        ChatSession.objects.filter(user=user).delete()
        self.stdout.write(f'已清除 {user.username} 的现有数据')

    def generate_emotion_records(self, user, days):
        """生成情绪记录"""
        emotions = ['positive', 'neutral', 'negative', 'anxiety', 'joy', 'sadness']
        keywords_pool = [
            ['压力', '考试', '焦虑'], ['开心', '朋友', '聊天'], ['疲惫', '失眠', '累'],
            ['工作', '加班', '烦躁'], ['家人', '温暖', '幸福'], ['未来', '迷茫', '担心'],
            ['运动', '健康', '放松'], ['学习', '进步', '充实'], ['孤独', 'emo', '难过']
        ]
        
        count = 0
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days-1)
        
        current_date = start_date
        while current_date <= end_date:
            # 每天生成1-3条记录
            for _ in range(random.randint(1, 3)):
                # 构建带时间的datetime
                hour = random.randint(8, 23)
                minute = random.randint(0, 59)
                created_at = datetime.combine(current_date, datetime.min.time()) + timedelta(hours=hour, minutes=minute)
                created_at = timezone.make_aware(created_at)
                
                # 随机情绪分数（倾向性：最近一周可能波动）
                days_ago = (end_date - current_date).days
                if days_ago < 7:
                    # 最近一周波动大一些
                    base_score = 0.3 + random.random() * 0.6
                else:
                    # 之前平稳一些
                    base_score = 0.4 + random.random() * 0.4
                
                sentiment_score = round(base_score, 2)
                emotion_type = random.choice(emotions)
                
                # 如果是低落情绪，提高负面关键词概率
                if sentiment_score < 0.4:
                    keywords = random.choice(keywords_pool[:3])  # 负面关键词
                elif sentiment_score > 0.7:
                    keywords = random.choice(keywords_pool[3:6])  # 正面关键词
                else:
                    keywords = random.choice(keywords_pool[6:])  # 中性关键词
                
                EmotionRecord.objects.create(
                    user=user,
                    emotion_type=emotion_type,
                    emotion_score=sentiment_score,
                    sentiment_score=sentiment_score,
                    confidence=0.8 + random.random() * 0.15,
                    emotions_detail={emotion_type: 0.8, 'neutral': 0.2},
                    keywords=keywords,
                    source_text=f"这是{current_date}的测试情绪记录",
                    source_type=random.choice(['assessment', 'chat', 'diary']),
                    created_at=created_at
                )
                count += 1
            
            current_date += timedelta(days=1)
        
        self.stdout.write(f'  生成情绪记录: {count} 条')

    def generate_assessments(self, user, days):
        """生成评估记录"""
        questions = [
            "最近一周，你经常因为学习压力而感到焦虑吗？",
            "你每天花多少时间在学习上？",
            "面对即将到来的考试，你紧张吗？",
            "你是否有失眠的情况？",
            "你是否有焦虑的情绪？"
        ]
        
        answers = [
            "有时候会焦虑，特别是考试前",
            "每天大概6-8小时",
            "有点紧张，但还好",
            "偶尔会失眠",
            "会有一些焦虑感"
        ]
        
        count = 0
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days-1)
        
        current_date = start_date
        while current_date <= end_date:
            # 每2-3天一次评估
            if random.random() < 0.4:
                # 创建评估会话
                session = AssessmentSession.objects.create(
                    user=user,
                    ai_prompt="学生学习压力评估",
                    created_at=current_date,
                    completed_at=current_date + timedelta(minutes=random.randint(5, 15))
                )
                
                # 创建问题
                for i, q_text in enumerate(questions):
                    question = AIQuestion.objects.create(
                        session=session,
                        content=q_text,
                        order=i
                    )
                    
                    # 创建回答
                    AIAnswer.objects.create(
                        question=question,
                        answer_text=answers[i]
                    )
                
                # 创建评估结果
                stress_score = random.randint(30, 80)
                stress_level = '低' if stress_score < 40 else '中' if stress_score < 70 else '高'
                
                AIEvaluation.objects.create(
                    session=session,
                    stress_score=stress_score,
                    stress_level=stress_level,
                    ai_summary=f"根据您的回答，您目前存在{stress_level}程度的学习压力。建议适当放松。"
                )
                
                count += 1
            
            current_date += timedelta(days=1)
        
        self.stdout.write(f'  生成评估记录: {count} 次')

    def generate_chat_sessions(self, user, days):
        """生成聊天记录"""
        count = 0
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days-1)
        
        current_date = start_date
        while current_date <= end_date:
            # 每3-4天一次聊天
            if random.random() < 0.3:
                session = ChatSession.objects.create(
                    user=user,
                    title=f"心情记录 {current_date.strftime('%m-%d')}",
                    created_at=current_date,
                    updated_at=current_date + timedelta(minutes=random.randint(5, 20)),
                    is_active=False,
                    ended_at=current_date + timedelta(minutes=random.randint(5, 20))
                )
                
                # 生成3-8条消息
                msg_count = random.randint(3, 8)
                for i in range(msg_count):
                    msg_time = current_date + timedelta(minutes=i*2)
                    
                    if i % 2 == 0:
                        # 用户消息
                        user_msgs = [
                            "今天感觉好累啊",
                            "考试没考好，有点难过",
                            "和朋友吵架了",
                            "最近总是失眠",
                            "工作压力好大",
                            "今天心情不错",
                            "有点想家了"
                        ]
                        content = random.choice(user_msgs)
                        sender = 'user'
                        
                        # 分析情绪（简化）
                        if '累' in content or '难过' in content or '压力' in content:
                            score = 0.3
                            emotion = 'negative'
                        elif '不错' in content or '开心' in content:
                            score = 0.8
                            emotion = 'positive'
                        else:
                            score = 0.5
                            emotion = 'neutral'
                        
                        ChatMessage.objects.create(
                            session=session,
                            sender=sender,
                            content=content,
                            emotion_score=score,
                            emotion_label=emotion,
                            created_at=msg_time
                        )
                    else:
                        # 树洞回复
                        bot_msgs = [
                            "听起来你今天真的很疲惫，辛苦了。",
                            "考试没考好确实会让人难过，我理解你的感受。",
                            "和朋友吵架最伤人心了，你现在一定很委屈吧。",
                            "失眠真的很折磨人，夜深人静的时候一个人醒着，一定很难受。",
                            "压力大的时候来树洞这里歇一歇吧。",
                            "看到你心情不错，我也觉得很开心。",
                            "想家的时候最难熬了，抱抱你。"
                        ]
                        ChatMessage.objects.create(
                            session=session,
                            sender='bot',
                            content=random.choice(bot_msgs),
                            created_at=msg_time
                        )
                
                session.message_count = msg_count
                session.save()
                count += 1
            
            current_date += timedelta(days=1)
        
        self.stdout.write(f'  生成聊天会话: {count} 次')