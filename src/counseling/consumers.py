# # counseling/consumers.py

# import json
# from channels.generic.websocket import AsyncWebsocketConsumer
# from channels.db import database_sync_to_async
# from django.utils import timezone
# from .models import CounselingRoom, CounselingMessage  # 修改这里


# class CounselingConsumer(AsyncWebsocketConsumer):
#     async def connect(self):
#         self.room_code = self.scope['url_route']['kwargs']['room_code']
#         self.room_group_name = f'counseling_{self.room_code}'
#         self.user = self.scope['user']
        
#         # 检查用户是否认证
#         if not self.user.is_authenticated:
#             print(f"WebSocket连接失败: 用户未认证")
#             await self.close()
#             return
        
#         # 检查咨询室是否存在
#         room = await self.get_room()
#         if not room:
#             print(f"WebSocket连接失败: 咨询室 {self.room_code} 不存在")
#             await self.close()
#             return
        
#         # 检查用户是否是参与者
#         if self.user != room.counselor and self.user != room.student:
#             print(f"WebSocket连接失败: 用户 {self.user.username} 无权访问咨询室 {self.room_code}")
#             await self.close()
#             return
        
#         # 加入房间组
#         await self.channel_layer.group_add(
#             self.room_group_name,
#             self.channel_name
#         )
        
#         await self.accept()
#         print(f"WebSocket连接成功: {self.user.username} 加入咨询室 {self.room_code}")
        
#         # 通知其他人有新用户加入
#         await self.channel_layer.group_send(
#             self.room_group_name,
#             {
#                 'type': 'user_join',
#                 'username': self.user.username
#             }
#         )
    
#     async def disconnect(self, close_code):
#         # 离开房间组
#         if hasattr(self, 'room_group_name'):
#             print(f"WebSocket断开: {self.user.username} 离开咨询室 {self.room_code}")
            
#             # 通知其他人用户离开
#             await self.channel_layer.group_send(
#                 self.room_group_name,
#                 {
#                     'type': 'user_leave',
#                     'username': self.user.username
#                 }
#             )
            
#             await self.channel_layer.group_discard(
#                 self.room_group_name,
#                 self.channel_name
#             )
    
#     async def receive(self, text_data):
#         """接收来自 WebSocket 的消息"""
#         try:
#             data = json.loads(text_data)
#             data['username'] = self.user.username
            
#             message_type = data.get('type')
#             print(f"收到消息类型: {message_type} 来自 {self.user.username}")
            
#             # 如果是聊天消息，保存到数据库
#             if message_type == 'message':
#                 content = data.get('content', '')
#                 if content:
#                     await self.save_message(content)
#                     # 添加时间戳
#                     data['timestamp'] = timezone.now().strftime('%H:%M')
            
#             # 转发消息给房间内所有人（包括自己）
#             await self.channel_layer.group_send(
#                 self.room_group_name,
#                 {
#                     'type': message_type,
#                     **data
#                 }
#             )
#         except json.JSONDecodeError:
#             print(f"无效的 JSON 数据: {text_data}")
#         except Exception as e:
#             print(f"处理消息时出错: {e}")
    
#     # 各种消息处理方法
#     async def offer(self, event):
#         """转发 offer"""
#         await self.send(text_data=json.dumps(event))
    
#     async def answer(self, event):
#         """转发 answer"""
#         await self.send(text_data=json.dumps(event))
    
#     async def ice_candidate(self, event):
#         """转发 ICE candidate"""
#         await self.send(text_data=json.dumps(event))
    
#     async def message(self, event):
#         """转发聊天消息"""
#         await self.send(text_data=json.dumps(event))
    
#     async def user_join(self, event):
#         """用户加入通知"""
#         await self.send(text_data=json.dumps(event))
    
#     async def user_leave(self, event):
#         """用户离开通知"""
#         await self.send(text_data=json.dumps(event))
    
#     async def room_ended(self, event):
#         """房间结束通知"""
#         await self.send(text_data=json.dumps(event))
    
#     @database_sync_to_async
#     def get_room(self):
#         """获取咨询室"""
#         try:
#             return CounselingRoom.objects.get(room_code=self.room_code)
#         except CounselingRoom.DoesNotExist:
#             return None
    
#     @database_sync_to_async
#     def save_message(self, content):
#         """保存消息到数据库"""
#         try:
#             room = CounselingRoom.objects.get(room_code=self.room_code)
#             CounselingMessage.objects.create(
#                 room=room,
#                 sender=self.user,
#                 content=content,
#                 created_at=timezone.now()
#             )
#             print(f"消息已保存: {self.user.username}: {content[:50]}")
#         except Exception as e:
#             print(f"保存消息失败: {e}")

# counseling/routing.py

# counseling/consumers.py

import json
from channels.generic.websocket import AsyncWebsocketConsumer

class VideoConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_code = self.scope['url_route']['kwargs']['room_code']
        self.room_group_name = f'room_{self.room_code}'

        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )

        await self.accept()

        # 通知房间有人加入
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_join',
                'sender': self.channel_name
            }
        )

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        data = json.loads(text_data)

        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'signal_message',
                'message': data,
                'sender': self.channel_name
            }
        )

    async def signal_message(self, event):
        # ❗不发给自己
        if event['sender'] == self.channel_name:
            return

        await self.send(text_data=json.dumps(event['message']))

    async def user_join(self, event):
        if event['sender'] == self.channel_name:
            return

        await self.send(text_data=json.dumps({
            'type': 'user_join'
        }))