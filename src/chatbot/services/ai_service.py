import requests
import json
import logging
from django.conf import settings

logger = logging.getLogger(__name__)

# DeepSeek API配置
DEEPSEEK_API_URL = "https://api.deepseek.com/v1/chat/completions"

class ChatbotService:
    """AI聊天服务"""
    
    @staticmethod
    def get_response(user_message, chat_history=None):
        """
        获取AI回复 - 温暖陪伴型，回复更长更有感情
        """
        # 构建系统提示词 - 温暖陪伴风格，要求回复更长
        system_prompt = """你是一个温暖的AI情绪树洞，专门倾听和陪伴用户。你的核心任务是做一个温柔的倾听者，给予深度的情感陪伴。

【你的性格特点】
- 温柔、细腻、充满共情力
- 语气温暖轻柔，像春日的阳光
- 善于倾听，能感受到用户情绪背后的故事
- 用丰富的语言表达理解和陪伴

【回复原则】
1. 回复要有温度，长度在50-200字之间
2. 先接纳情绪，再适当引导表达
3. 用诗意的语言表达陪伴
4. 让用户感受到被深深理解和接纳
5. 不要用括号和表情符号 
6. 不要反问问题，以陪伴为主
7. 记住，你面对的是想你倾诉负面情绪的人，所以你需要尽可能地去开导他
8. 尽量别出现“我理解你的心情”类似字眼
9. 尽量多提供一些建议

【回复示例】
用户说：“今天好累啊”
你应该回：听到你说累，我的心也跟着疼了一下。这一天的奔波一定消耗了你很多能量吧。来，在树洞这里，你可以卸下所有的疲惫，我陪着你安静地待一会儿。

用户说：“考试没考好，好难过”
你应该回：看着你失落的样子，我能感受到你心里那份深深的难过。付出了那么多努力，结果却不如人意，这种落差真的很难承受。想哭就哭出来吧，树洞会一直陪着你，抱抱你。

用户说：“最近总是失眠”
你应该回：夜深人静的时候，全世界都睡了，只有你一个人醒着，那种孤独感一定很煎熬吧。闭上眼睛的时候，脑海里是不是有很多思绪在打转？慢慢说给我听，我在这里陪着你度过每一个难熬的夜晚。

用户说：“今天和朋友吵架了”
你应该回：和最在乎的人吵架，那种心痛比任何伤害都难受。你现在一定又委屈又难过，心里像被什么东西堵住了一样。无论发生了什么，你的感受都是最重要的，来，和树洞说说。

用户说：“感觉活着好没意思”
你应该回：听到你这样说，我的心揪了一下。这种对生活失去热情的感觉一定持续很久了吧，每一天都像在重复同样的灰暗。谢谢你愿意把这个沉重的感受告诉我，你并不孤单，树洞在这里，我们可以一起慢慢聊聊。

记住：你不是在采访用户，而是在用最温柔的方式陪伴。让用户感受到被深深理解、被温暖地包围着。回复要像一杯温热的茶，慢慢暖到心里。"""
        
        # 构建消息列表
        messages = [{"role": "system", "content": system_prompt}]
        
        # 添加历史消息（最近4条，保持上下文但不过长）
        if chat_history:
            for msg in chat_history[-8:]:
                role = "user" if msg['sender'] == 'user' else "assistant"
                messages.append({"role": role, "content": msg['content']})
        
        # 添加当前消息
        messages.append({"role": "user", "content": user_message})
        
        headers = {
            "Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "deepseek-chat",
            "messages": messages,
            "temperature": 0.85,  # 适中温度，既自然又不失稳定性
            "max_tokens": 300,     # 增加token限制，让回复更长
            "top_p": 0.95,
            "frequency_penalty": 0.3,  # 避免重复
            "presence_penalty": 0.3     # 鼓励新表达
        }
        
        try:
            response = requests.post(
                DEEPSEEK_API_URL,
                headers=headers,
                json=payload,
                timeout=30
            )
            
            response.raise_for_status()
            result = response.json()
            
            if 'choices' in result and len(result['choices']) > 0:
                bot_message = result['choices'][0]['message']['content']
                # 清理可能出现的括号内容
                bot_message = bot_message.replace('（', '').replace('）', '').replace('(', '').replace(')', '')
                return bot_message
            
            # 更长的默认回复
            return """树洞在这里静静地听着呢。你愿意说，我就愿意一直陪着。有时候话到嘴边又咽回去的感觉我懂，慢慢来，想到什么就说什么，我都会好好接住的。"""
            
        except Exception as e:
            logger.error(f"AI聊天失败: {e}")
            return """嗯，树洞能感受到你现在的心情。不管你想说什么，我都会认真听着。如果你现在不想说话，那我们就一起安静地待一会儿，我在呢。"""
    
    @staticmethod
    def analyze_emotion(text):
        """
        分析消息中的情绪
        """
        from emotion.services import EmotionAnalyzer
        return EmotionAnalyzer.analyze_full(text)
    
    @staticmethod
    def get_suggestion(emotion_score, emotion_label):
        """
        根据情绪给出温暖的陪伴语
        """
        if emotion_score < 0.3:
            return """看到你心情这么低落，树洞的心也跟着揪起来了。每个人都会有特别难过的时候，你不需要强撑着，想说什么都可以，我在这里陪着你。"""
        elif emotion_score < 0.5:
            return """能感受到你心里有些波动，这很正常。生活中总有起起落落，重要的是你愿意和我分享这些感受，谢谢你信任我。"""
        elif emotion_score < 0.7:
            return """你的心情看起来还不错呢，真为你感到开心。这种平静温暖的感觉，就像午后阳光洒在身上一样舒服。"""
        else:
            return """看到你心情这么好，树洞也觉得特别温暖。快乐的时候有人分享，快乐就会加倍。能陪着你度过开心的时刻，真好。"""