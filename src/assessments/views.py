# assessments/views.py

import os
import logging
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import AssessmentSession, AIQuestion, AIAnswer, AIEvaluation
from .ai_service import generate_questions, evaluate_answers, rate_question
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from django.conf import settings
from django.http import HttpResponse
from emotion.services import EmotionAnalyzer
from emotion.models import EmotionRecord
from django.contrib.contenttypes.models import ContentType

# 配置logger
logger = logging.getLogger(__name__)

@login_required
def start_assessment(request):
    """
    开始新的评估 - 优先调用API生成问题
    """
    # 创建评估会话
    session = AssessmentSession.objects.create(
        user=request.user,
        ai_prompt="学生学习压力评估"
    )
    
    # 添加调试信息
    logger.info(f"开始为会话 {session.id} 生成问题")
    
    # 第一步：优先调用API生成问题（force_new=True）
    questions = generate_questions(session=session, force_new=True)
    
    # 检查生成的问题
    if questions:
        logger.info(f"成功生成 {len(questions)} 个问题")
        # 打印每个问题的前50个字符用于调试
        for i, q in enumerate(questions, 1):
            logger.info(f"问题{i}: {q[:50]}...")
        
        messages.success(request, f"评估已开始，共 {len(questions)} 个问题，请认真回答。")
    else:
        logger.error(f"无法为会话 {session.id} 生成任何问题")
        messages.error(request, "系统暂时无法生成问题，请稍后再试。")
        # 如果生成失败，删除创建的会话
        session.delete()
        return redirect('home')
    
    return redirect('assessments:fill', session_id=session.id)


@login_required
def fill_assessment(request, session_id):
    """
    填写评估问卷
    """
    session = get_object_or_404(AssessmentSession, id=session_id, user=request.user)
    questions = session.questions.all().order_by("order")
    
    # 验证问题数量
    question_count = questions.count()
    logger.info(f"会话 {session_id} 的问题数量: {question_count}")
    
    if question_count == 0:
        logger.error(f"会话 {session_id} 没有问题，重新生成")
        messages.error(request, "该会话没有问题，正在重新生成...")
        return redirect('assessments:start')
    
    if question_count < 5:
        logger.warning(f"会话 {session_id} 只有 {question_count} 个问题，不足5个")
        messages.warning(request, f"当前只有 {question_count} 个问题，但评估仍可继续")
    
    if request.method == "POST":
        # 验证答案
        all_answered = True
        for q in questions:
            answer_text = request.POST.get(str(q.id))
            if not answer_text or not answer_text.strip():
                all_answered = False
                messages.warning(request, f"请回答问题：{q.content[:30]}...")
                break
        
        if not all_answered:
            return render(request, "assessments/fill.html", {
                "questions": questions,
                "session": session,
                "question_count": question_count
            })
        
        # 保存答案
        for q in questions:
            answer_text = request.POST.get(str(q.id))
            AIAnswer.objects.create(
                question=q,
                answer_text=answer_text.strip()
            )
        
        if request.method == "POST":
        # 保存答案
            for q in questions:
                answer_text = request.POST.get(str(q.id))
                answer = AIAnswer.objects.create(
                question=q,
                answer_text=answer_text.strip()
                )
            
            # 分析情绪并保存
                EmotionAnalyzer.analyze_full(
                    text=answer_text,
                    user=request.user,
                    save_record=True,
                    source_type='assessment',
                    source_id=str(q.id)
                )

        # 更新会话完成时间
        session.completed_at = timezone.now()
        session.save()
        
        return redirect('assessments:evaluate', session_id=session.id)

    return render(request, "assessments/fill.html", {
        "questions": questions,
        "session": session,
        "question_count": question_count
    })


@login_required
def ai_evaluate(request, session_id):
    """
    AI评估答案
    """
    session = get_object_or_404(AssessmentSession, id=session_id, user=request.user)
    
    # 构建回答列表
    answer_list = []
    for q in session.questions.all().order_by('order'):
        answer = q.answers.first()
        if answer:
            answer_list.append({
                "question": q.content,
                "answer": answer.answer_text
            })
    
    if not answer_list:
        messages.error(request, "没有找到答案记录，请重新评估。")
        return redirect('assessments:start')
    
    # 调用AI评估
    result = evaluate_answers(answer_list)
    
    # 检查评估结果是否有效
    if result is None:
        logger.error(f"评估失败，返回None，会话ID: {session_id}")
        messages.error(request, "评估过程中出现错误，请稍后再试。")
        return redirect('assessments:history')
    
    # 验证返回的数据格式
    required_keys = ['stress_score', 'stress_level', 'summary']
    if not all(key in result for key in required_keys):
        logger.error(f"评估结果格式不正确: {result}")
        messages.error(request, "评估结果格式错误，请稍后再试。")
        return redirect('assessments:history')
    
    # 确保压力分数在有效范围内
    try:
        stress_score = int(result['stress_score'])
        stress_score = max(0, min(100, stress_score))  # 限制在0-100之间
    except (ValueError, TypeError):
        stress_score = 50
        result['stress_level'] = '中'
    
    # 确保压力级别有效
    valid_levels = ['低', '中', '高']
    if result['stress_level'] not in valid_levels:
        if stress_score <= 40:
            result['stress_level'] = '低'
        elif stress_score <= 70:
            result['stress_level'] = '中'
        else:
            result['stress_level'] = '高'
    
    # 保存评估结果
    try:
        evaluation = AIEvaluation.objects.create(
            session=session,
            stress_score=stress_score,
            stress_level=result['stress_level'],
            ai_summary=result['summary']
        )
        logger.info(f"评估结果保存成功，会话ID: {session_id}")
        
        # ========== 新增：将评估结果保存到情绪记录 ==========
        try:
            # 将压力分数(0-100)映射到情绪分数(0-1)
            emotion_score = stress_score / 100.0
            
            # 将压力等级映射到情绪类型
            emotion_type = 'neutral'  # 默认
            if result['stress_level'] == '低':
                emotion_type = 'positive'  # 低压力 -> 积极
            elif result['stress_level'] == '中':
                emotion_type = 'neutral'   # 中等压力 -> 中性
            elif result['stress_level'] == '高':
                emotion_type = 'anxiety'   # 高压力 -> 焦虑
            
            # 创建情绪记录
            from emotion.models import EmotionRecord
            EmotionRecord.objects.create(
                user=request.user,
                emotion_type=emotion_type,
                emotion_score=emotion_score,
                sentiment_score=emotion_score,
                confidence=0.9,
                emotions_detail={
                    'stress_level': result['stress_level'],
                    'stress_score': stress_score,
                    'source': '问卷评估'
                },
                keywords=['压力', '问卷', result['stress_level'] + '压力'],
                source_text=result['summary'][:200],  # 取前200字符
                source_type='assessment',
                source_id=str(session.id),
                created_at=session.completed_at or timezone.now()
            )
            logger.info(f"情绪记录保存成功，会话ID: {session_id}")
        except Exception as e:
            logger.error(f"保存情绪记录失败: {e}")
        # ========== 新增结束 ==========
        
    except Exception as e:
        logger.error(f"保存评估结果失败: {e}")
        messages.error(request, "保存评估结果失败，请稍后再试。")
        return redirect('assessments:history')
    
    return render(request, "assessments/result.html", {
        "result": {
            'stress_score': stress_score,
            'stress_level': result['stress_level'],
            'summary': result['summary']
        },
        "session": session,
        "evaluation": evaluation
    })


@login_required
def rate_question_view(request, question_id):
    """
    用户评价问题质量
    """
    if request.method == 'POST':
        score = request.POST.get('score')
        if score:
            rate_question(question_id, int(score))
            messages.success(request, "感谢您的评价！")
    
    return redirect(request.META.get('HTTP_REFERER', 'assessments:start'))


@login_required
def history_assessments(request):
    """
    查看历史评估记录
    """
    sessions = AssessmentSession.objects.filter(
        user=request.user,
        completed_at__isnull=False
    ).order_by('-created_at')
    
    return render(request, "assessments/history.html", {
        "sessions": sessions
    })


@login_required
def view_assessment_detail(request, session_id):
    """
    查看评估详情
    """
    session = get_object_or_404(AssessmentSession, id=session_id, user=request.user)
    questions = session.questions.all().order_by('order')
    evaluation = session.evaluations.first()
    
    return render(request, "assessments/detail.html", {
        "session": session,
        "questions": questions,
        "evaluation": evaluation
    })

@login_required
def export_assessment_pdf(request, session_id):
    """
    导出评估结果为PDF
    """
    session = get_object_or_404(AssessmentSession, id=session_id, user=request.user)
    questions = session.questions.all().order_by('order')
    evaluation = session.evaluations.first()
    
    # 创建HTTP响应
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="阶段性评估报告_{session.created_at.strftime("%Y%m%d_%H%M")}.pdf"'
    
    # 创建PDF文档
    doc = SimpleDocTemplate(response, pagesize=A4)
    story = []
    
    # 注册中文字体
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    
    # 尝试使用系统字体
    try:
        # Windows系统字体路径
        font_path = "C:/Windows/Fonts/simhei.ttf"  # 黑体
        if os.path.exists(font_path):
            pdfmetrics.registerFont(TTFont('SimHei', font_path))
        else:
            # 如果没有中文字体，使用默认字体
            pass
    except:
        pass
    
    # 获取样式
    styles = getSampleStyleSheet()
    
    # 创建中文字体样式
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#667eea'),
        alignment=1,  # 居中
        spaceAfter=30,
        fontName='SimHei' if 'SimHei' in pdfmetrics.getRegisteredFontNames() else 'Helvetica'
    )
    
    heading_style = ParagraphStyle(
        'CustomHeading',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=colors.HexColor('#333333'),
        spaceAfter=12,
        spaceBefore=20,
        fontName='SimHei' if 'SimHei' in pdfmetrics.getRegisteredFontNames() else 'Helvetica'
    )
    
    normal_style = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=12,
        leading=20,
        spaceAfter=10,
        fontName='SimHei' if 'SimHei' in pdfmetrics.getRegisteredFontNames() else 'Helvetica'
    )
    
    # 添加标题
    story.append(Paragraph("阶段性评估报告", title_style))
    story.append(Spacer(1, 0.2*inch))
    
    # 基本信息
    story.append(Paragraph("基本信息", heading_style))
    info_data = [
        ["用户名:", session.user.username],
        ["评估时间:", session.created_at.strftime("%Y-%m-%d %H:%M:%S")],
        ["完成时间:", session.completed_at.strftime("%Y-%m-%d %H:%M:%S") if session.completed_at else "未完成"],
    ]
    
    info_table = Table(info_data, colWidths=[2*inch, 4*inch])
    info_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'SimHei' if 'SimHei' in pdfmetrics.getRegisteredFontNames() else 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 12),
        ('TEXTCOLOR', (0, 0), (0, -1), colors.grey),
        ('TEXTCOLOR', (1, 0), (1, -1), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 0.3*inch))
    
    # 评估结果
    if evaluation:
        story.append(Paragraph("评估结果", heading_style))
        
        # 压力分数
        story.append(Paragraph(f"压力分数: {evaluation.stress_score} 分", normal_style))
        
        # 压力等级
        level_color = colors.green
        if evaluation.stress_level == '中':
            level_color = colors.orange
        elif evaluation.stress_level == '高':
            level_color = colors.red
            
        level_text = f"压力等级: {evaluation.stress_level}"
        level_para = Paragraph(level_text, normal_style)
        story.append(level_para)
        
        # AI分析
        story.append(Spacer(1, 0.1*inch))
        story.append(Paragraph("AI分析报告:", heading_style))
        
        # 分行显示总结
        summary_lines = evaluation.ai_summary.split('\n')
        for line in summary_lines:
            if line.strip():
                story.append(Paragraph(line, normal_style))
        
        story.append(Spacer(1, 0.3*inch))
    
    # 问答详情
    story.append(Paragraph("问答详情", heading_style))
    
    for i, question in enumerate(questions, 1):
        # 问题
        story.append(Paragraph(f"问题 {i}:", normal_style))
        story.append(Paragraph(question.content, normal_style))
        
        # 回答
        answer = question.answers.first()
        if answer:
            story.append(Paragraph("回答:", normal_style))
            story.append(Paragraph(answer.answer_text, normal_style))
        else:
            story.append(Paragraph("未回答", normal_style))
        
        story.append(Spacer(1, 0.1*inch))
    
    # 页脚
    story.append(Spacer(1, 0.5*inch))
    footer_text = f"报告生成时间: {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}"
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.grey,
        alignment=1,
        fontName='SimHei' if 'SimHei' in pdfmetrics.getRegisteredFontNames() else 'Helvetica'
    )
    story.append(Paragraph(footer_text, footer_style))
    
    # 构建PDF
    doc.build(story)
    
    return response