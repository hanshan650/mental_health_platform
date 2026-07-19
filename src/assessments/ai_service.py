# assessments/ai_service.py

import requests
import json
import logging
import re
import random
from django.db import models
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from .models import QuestionBank, AIQuestion,AssessmentSession

logger = logging.getLogger(__name__)

# DeepSeek API配置
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"

# 问题类别映射
CATEGORY_KEYWORDS = {
    '学业负担': ['作业', '课业', '学习任务', '学业', '负担', '繁重'],
    '考试压力': ['考试', '测验', '成绩', '分数', '排名', '升学'],
    '时间管理': ['时间', '熬夜', '作息', '安排', '计划'],
    '家庭期望': ['父母', '家人', '期望', '失望', '压力'],
    '未来规划': ['未来', '前途', '职业', '大学', '迷茫'],
    '人际关系': ['同学', '朋友', '老师', '比较', '竞争'],
    '自我认知': ['自信', '焦虑', '紧张', '担心', '害怕', '情绪']
}

def generate_questions(session=None, user=None, force_new=True):
    """
    生成问题，优先调用API生成新问题，失败则从数据库获取
    
    参数:
        session: AssessmentSession对象
        user: 当前用户
        force_new: 是否强制调用API生成新问题
    
    返回:
        list: 问题列表
    """
    questions = None
    
    # 获取用户近期统计（用于调试）
    if user:
        get_user_recent_stats(user)
    
    # 第一步：优先调用API生成新问题
    if force_new:
        logger.info("🔄 优先调用API生成新问题...")
        api_questions = generate_questions_from_api()
        
        if api_questions and len(api_questions) >= 5:
            logger.info(f"✅ API生成问题成功，生成了 {len(api_questions)} 个问题")
            save_questions_to_bank(api_questions)
            questions = api_questions
        else:
            logger.warning("⚠️ API调用失败，尝试从数据库获取")
    
    # 第二步：从数据库获取（排除30天内回答过的）
    if not questions and user:
        logger.info("🔄 尝试从数据库获取问题（排除30天内回答过的）...")
        questions = get_questions_from_db(user=user, exclude_days=30)
        if questions:
            logger.info(f"✅ 从数据库获取问题成功，获取了 {len(questions)} 个问题")
    
    # 第三步：如果用户未登录或数据库获取失败
    if not questions and not user:
        logger.info("🔄 用户未登录，直接从数据库获取...")
        questions = get_questions_from_db(user=None)
    
    # 第四步：使用默认问题
    if not questions:
        logger.warning("⚠️ 使用默认问题")
        questions = get_default_questions()
    
    # 确保有5个问题
    if len(questions) < 5:
        default_q = get_default_questions()
        questions = (questions + default_q)[:5]
    
    # 保存到会话
    if session and questions:
        save_questions_to_session(session, questions)
        logger.info(f"✅ 已保存 {len(questions)} 个问题到会话 {session.id}")
    
    return questions

from django.utils import timezone
from datetime import timedelta

def get_questions_from_db(user=None, exclude_days=30):
    """
    从问题库获取高质量问题，排除用户近期回答过的问题
    
    参数:
        user: 当前用户
        exclude_days: 多少天内回答过的问题要排除（默认30天）
    
    返回:
        list: 问题内容列表
    """
    try:
        # 基础查询：获取活跃的问题
        base_query = QuestionBank.objects.filter(is_active=True)
        
        if user:
            # 计算时间阈值：30天前
            time_threshold = timezone.now() - timedelta(days=exclude_days)
            
            # 获取用户在指定时间内回答过的问题
            recent_answered = AIQuestion.objects.filter(
                session__user=user,
                answers__isnull=False,
                session__completed_at__gte=time_threshold  # 最近30天内完成的评估
            ).values_list('content', flat=True).distinct()
            
            # 从查询中排除这些问题
            base_query = base_query.exclude(content__in=recent_answered)
            
            logger.info(f"用户 {user.username} 最近 {exclude_days} 天内已回答过 {len(recent_answered)} 个问题")
            
            # 获取用户所有时间回答过的问题（用于统计）
            all_answered = AIQuestion.objects.filter(
                session__user=user,
                answers__isnull=False
            ).values_list('content', flat=True).distinct()
            
            logger.info(f"用户总共回答过 {len(all_answered)} 个不同问题")
        
        # 检查可用问题数量
        available_count = base_query.count()
        
        if available_count < 5:
            logger.info(f"适合该用户的问题不足 (现有: {available_count})")
            
            if available_count == 0:
                # 完全没有未答问题，放宽时间限制
                logger.warning("最近30天内无可用问题，放宽到60天")
                return get_questions_from_db(user=user, exclude_days=60)
            else:
                # 部分未答问题不足5个，从更早的问题中补充
                older_questions = QuestionBank.objects.filter(
                    is_active=True
                ).exclude(
                    content__in=recent_answered  # 排除近期回答的
                ).order_by('usage_count')[:5-available_count]
                
                # 合并近期可用的和老问题
                questions = list(base_query) + list(older_questions)
                questions.sort(key=lambda x: x.usage_count)
                
                logger.info(f"从近期可用和更早问题中选择了 {len(questions)} 个问题")
                return [q.content for q in questions[:5]]
        
        # 选择策略：优先选择使用次数少、不同类别的问题
        questions = []
        selected_categories = set()
        
        # 先按类别选择
        for category, _ in QuestionBank._meta.get_field('category').choices:
            if category:
                category_questions = base_query.filter(
                    category=category
                ).order_by('usage_count')[:2]
                
                for q in category_questions:
                    if len(questions) >= 5:
                        break
                    if q not in questions:
                        questions.append(q)
                        selected_categories.add(category)
                
                if len(questions) >= 5:
                    break
        
        # 如果还不够，从剩余问题中选择
        if len(questions) < 5:
            remaining = base_query.exclude(id__in=[q.id for q in questions])
            if remaining.exists():
                remaining = remaining.order_by('usage_count')
                for q in remaining:
                    if len(questions) >= 5:
                        break
                    if q not in questions:
                        questions.append(q)
        
        question_contents = [q.content for q in questions[:5]]
        logger.info(f"为用户选择了 {len(question_contents)} 个问题")
        
        return question_contents
        
    except Exception as e:
        logger.error(f"从数据库获取问题失败: {e}")
        return None


def save_questions_to_bank(questions, source='AI生成'):
    """
    将问题保存到问题库
    
    参数:
        questions: 问题列表
        source: 问题来源
    """
    try:
        with transaction.atomic():
            saved_count = 0
            updated_count = 0
            skipped_count = 0
            
            for q_text in questions:
                # 清理问题文本
                q_text = q_text.strip()
                if not q_text:  # 跳过空文本
                    continue
                
                # 检查是否已存在
                existing_question = QuestionBank.objects.filter(content=q_text).first()
                
                if existing_question:
                    # 问题已存在，更新使用次数和来源（如果来源不同）
                    existing_question.usage_count += 1
                    
                    # 可选：如果新来源与旧来源不同，可以更新
                    if source != existing_question.source:
                        existing_question.source = f"{existing_question.source},{source}"
                    
                    existing_question.save(update_fields=['usage_count', 'source', 'updated_at'])
                    updated_count += 1
                    logger.debug(f"问题已存在，更新使用次数: {q_text[:50]}...")
                else:
                    # 自动分类
                    category = auto_categorize_question(q_text)
                    
                    # 新增问题
                    QuestionBank.objects.create(
                        content=q_text,
                        category=category,
                        source=source,
                        usage_count=1,  # 初始使用次数设为1，因为这次使用算一次
                        avg_score=0.0,
                        is_active=True
                    )
                    saved_count += 1
                    logger.info(f"问题已保存到库: {q_text[:50]}...")
            
            logger.info(f"问题库更新完成: 新增 {saved_count} 个，更新 {updated_count} 个，跳过 {skipped_count} 个")
            
    except Exception as e:
        logger.error(f"保存问题到库失败: {e}")


def auto_categorize_question(question_text):
    """
    自动为问题分类
    """
    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in question_text:
                return category
    return None  # 无法分类


def save_questions_to_session(session, questions):
    """
    将问题保存到会话，并更新问题库中的使用次数
    
    参数:
        session: AssessmentSession对象
        questions: 问题内容列表
    """
    try:
        # 先删除可能存在的旧问题
        deleted_count, _ = session.questions.all().delete()
        logger.info(f"已删除会话 {session.id} 的 {deleted_count} 个旧问题")
        
        print(f"准备保存 {len(questions)} 个问题到会话 {session.id}")
        
        # 创建新问题
        created_count = 0
        for index, q_text in enumerate(questions):
            # 创建会话问题
            question = AIQuestion.objects.create(
                session=session,
                content=q_text,
                order=index
            )
            created_count += 1
            print(f"已保存问题 {index+1}: {q_text[:30]}...")
            
            # 更新问题库中的使用次数（使用 F 表达式）
            try:
                QuestionBank.objects.filter(content=q_text, is_active=True).update(
                    usage_count=models.F('usage_count') + 1
                )
            except Exception as e:
                logger.warning(f"更新问题库使用次数失败: {e}")
        
        logger.info(f"已保存 {created_count} 个问题到会话 {session.id}")
        
        # 验证保存的数量
        saved_questions = session.questions.all()
        logger.info(f"数据库中的问题数量: {saved_questions.count()}")
        
        return created_count
        
    except Exception as e:
        logger.error(f"保存问题到会话失败: {e}")
        print(f"保存问题异常: {e}")
        return 0

def generate_questions_from_api():
    """
    调用DeepSeek API生成新问题
    """
    prompt = """你是一个专业的心理咨询师，请生成8-10个用于评估中国学生学习压力的开放式问题。

要求：
1. 问题要针对中国学生的学习压力
2. 问题应该是开放式的，让学生能够详细描述
3. 问题要涵盖以下不同方面：
   - 学业负担
   - 考试压力
   - 时间管理
   - 家庭期望
   - 未来规划
   - 人际关系
   - 自我认知
4. 以严格的JSON数组格式返回，格式如下：
["问题1", "问题2", "问题3", "问题4", "问题5", "问题6", "问题7", "问题8"]

请直接返回JSON数组，不要包含任何其他说明文字。"""

    headers = {
        "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": "你是一个专业的心理咨询师，专门评估学生学习压力。请生成多样化、高质量的问题。"
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.8,  # 稍高温度增加多样性
        "max_tokens": 1500,
        "top_p": 0.95
    }
    
    try:
        logger.info("正在调用DeepSeek API生成问题...")
        
        response = requests.post(
            DEEPSEEK_API_URL,
            headers=headers,
            json=payload,
            timeout=30
        )
        
        response.raise_for_status()
        result = response.json()
        
        if 'choices' in result and len(result['choices']) > 0:
            content = result['choices'][0]['message']['content']
            
            # 提取JSON
            content = content.strip()
            if '```json' in content:
                content = content.split('```json')[1].split('```')[0].strip()
            elif '```' in content:
                content = content.split('```')[1].split('```')[0].strip()
            
            questions = json.loads(content)
            
            if isinstance(questions, list) and len(questions) >= 5:
                logger.info(f"API成功生成 {len(questions)} 个问题")
                return questions[:8]  # 返回前8个
        
        logger.error(f"API返回格式错误: {result}")
        return None
        
    except Exception as e:
        logger.error(f"API调用失败: {e}")
        return None


def get_default_questions():
    """
    获取默认问题（作为最后的备选）
    """
    return [
        "最近一周，你经常因为学习压力而感到焦虑或紧张吗？请描述一下具体情况。",
        "你每天花多少时间在学习上？包括上课、作业和自主复习的时间。",
        "面对即将到来的考试或重要评估，你通常有什么感受？会如何准备？",
        "学习压力是否影响了你的睡眠质量或日常生活？如果有，请具体说明。",
        "当感到学习压力大时，你通常会采取什么方式来缓解？这些方法有效吗？"
    ]


def evaluate_answers(answer_list):
    """
    评估学生回答
    """
    prompt = f"""你是一个专业的心理咨询师，请根据学生的回答评估其学习压力情况。

学生的回答：
{json.dumps(answer_list, ensure_ascii=False, indent=2)}

请评估其压力情况，并严格按照以下JSON格式返回：
{{
    "stress_score": 0-100之间的整数,
    "stress_level": "低" 或 "中" 或 "高",
    "summary": "详细的分析说明（100-200字）"
}}

要求：
1. stress_score 根据回答的严重程度给出分数
2. stress_level 对应分数：0-40为低，41-70为中，71-100为高
3. summary 要包含具体建议和关怀性语言
4. 直接返回JSON，不要包含其他文字
"""

    headers = {
        "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "deepseek-chat",
        "messages": [
            {
                "role": "system",
                "content": "你是一个专业的心理咨询师，擅长评估学生学习压力并提供建议。"
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.5,
        "max_tokens": 1500
    }
    
    try:
        logger.info("正在调用DeepSeek API评估答案...")
        
        response = requests.post(
            DEEPSEEK_API_URL,
            headers=headers,
            json=payload,
            timeout=30
        )
        
        response.raise_for_status()
        result = response.json()
        
        if 'choices' in result and len(result['choices']) > 0:
            content = result['choices'][0]['message']['content']
            logger.debug(f"API返回内容: {content}")
            
            # 清理内容
            content = content.strip()
            if '```json' in content:
                content = content.split('```json')[1].split('```')[0].strip()
            elif '```' in content:
                content = content.split('```')[1].split('```')[0].strip()
            
            # 尝试提取JSON对象
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                content = json_match.group()
            
            evaluation = json.loads(content)
            
            # 验证返回的数据
            if isinstance(evaluation, dict):
                # 确保有必要的字段
                if 'stress_score' not in evaluation:
                    evaluation['stress_score'] = 50
                if 'stress_level' not in evaluation:
                    evaluation['stress_level'] = '中'
                if 'summary' not in evaluation:
                    evaluation['summary'] = "无法生成详细分析。"
                
                logger.info(f"评估成功: 压力分数={evaluation['stress_score']}, 级别={evaluation['stress_level']}")
                return evaluation
            
    except requests.exceptions.Timeout:
        logger.error("DeepSeek API 请求超时")
    except requests.exceptions.ConnectionError as e:
        logger.error(f"DeepSeek API 连接错误: {e}")
    except requests.exceptions.HTTPError as e:
        logger.error(f"DeepSeek API HTTP错误: {e}")
        if response.status_code == 401:
            logger.error("API密钥无效，请检查DEEPSEEK_API_KEY设置")
    except json.JSONDecodeError as e:
        logger.error(f"JSON解析失败: {e}, 原始内容: {content}")
    except Exception as e:
        logger.error(f"评估过程出错: {e}", exc_info=True)
    
    # 返回默认评估
    logger.warning("使用默认评估结果")
    return {
        "stress_score": 50,
        "stress_level": "中",
        "summary": "根据您的回答分析，您目前可能存在中等程度的学习压力。建议您合理安排学习时间，保持良好作息，适当进行体育锻炼。如果压力持续较大，建议寻求专业帮助。"
    }

def rate_question(question_id, score):
    """
    用户评价问题质量
    
    参数:
        question_id: AIQuestion ID
        score: 评分 (1-5)
    """
    try:
        question = AIQuestion.objects.get(id=question_id)
        # 更新问题库中的评分
        bank_question = QuestionBank.objects.filter(content=question.content).first()
        if bank_question:
            # 更新平均分
            total = bank_question.avg_score * bank_question.usage_count
            bank_question.usage_count += 1
            bank_question.avg_score = (total + score) / bank_question.usage_count
            bank_question.save()
            logger.info(f"问题 {question_id} 获得评分: {score}")
    except Exception as e:
        logger.error(f"评分失败: {e}")

def get_user_recent_stats(user, days=30):
    """
    获取用户近期的答题统计
    """
    try:
        time_threshold = timezone.now() - timedelta(days=days)
        
        # 近期完成的评估
        recent_sessions = AssessmentSession.objects.filter(
            user=user,
            completed_at__gte=time_threshold
        ).count()
        
        # 近期回答的问题
        recent_answers = AIQuestion.objects.filter(
            session__user=user,
            answers__isnull=False,
            session__completed_at__gte=time_threshold
        ).count()
        
        # 近期回答的不同问题
        recent_unique = AIQuestion.objects.filter(
            session__user=user,
            answers__isnull=False,
            session__completed_at__gte=time_threshold
        ).values('content').distinct().count()
        
        logger.info(f"用户 {user.username} 最近 {days} 天:")
        logger.info(f"- 完成评估: {recent_sessions} 次")
        logger.info(f"- 回答问题: {recent_answers} 个")
        logger.info(f"- 不同问题: {recent_unique} 个")
        
        return {
            'sessions': recent_sessions,
            'total_answers': recent_answers,
            'unique_questions': recent_unique
        }
        
    except Exception as e:
        logger.error(f"获取用户统计失败: {e}")
        return None