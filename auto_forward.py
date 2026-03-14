#!/usr/bin/env python3
"""
全自动群消息转发工具
功能：自动将源群1081205709的所有消息转发到目标群1083478726
支持：文字、图片、文件、语音等所有消息类型
无需@机器人，完全自动转发
"""
import websockets
import asyncio
import json
import requests
from datetime import datetime

# 配置
SOURCE_GROUP = 1081205709  # 源群号
TARGET_GROUP = 1083478726  # 目标群号
GO_CQHTTP_URL = "http://127.0.0.1:5700"  # go-cqhttp的API地址

async def send_group_msg(group_id, message):
    """发送消息到群"""
    try:
        data = {
            "group_id": group_id,
            "message": message
        }
        response = requests.post(f"{GO_CQHTTP_URL}/send_group_msg", json=data, timeout=10)
        return response.status_code == 200 and response.json().get("status") == "ok"
    except Exception as e:
        print(f"发送消息失败: {e}")
        return False

def build_forward_message(event):
    """构建转发消息内容"""
    sender = event.get("sender", {})
    sender_name = sender.get("nickname", "未知用户")
    sender_id = sender.get("user_id", "")
    message = event.get("message", "")
    message_type = event.get("message_type", "")
    
    # 构建带头部的转发消息
    forward_content = [
        {
            "type": "text",
            "data": {
                "text": f"📩 来自群【{SOURCE_GROUP}】\n👤 {sender_name}({sender_id})\n⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            }
        }
    ]
    
    # 加上原消息内容
    if isinstance(message, list):
        forward_content.extend(message)
    else:
        forward_content.append({
            "type": "text",
            "data": {"text": str(message)}
        })
    
    return forward_content

async def handle_event(event):
    """处理收到的事件"""
    # 只处理群消息
    if event.get("post_type") != "message" or event.get("message_type") != "group":
        return
    
    group_id = event.get("group_id")
    # 只处理源群的消息
    if group_id != SOURCE_GROUP:
        return
    
    print(f"收到源群消息: {event.get('sender', {}).get('nickname')} - {event.get('raw_message', '')}")
    
    # 构建转发消息
    forward_msg = build_forward_message(event)
    
    # 转发到目标群
    success = await send_group_msg(TARGET_GROUP, forward_msg)
    
    if success:
        print(f"✅ 转发成功到目标群 {TARGET_GROUP}")
    else:
        print(f"❌ 转发失败到目标群 {TARGET_GROUP}")

async def main():
    """主函数，连接go-cqhttp的WebSocket"""
    print("启动自动转发工具...")
    print(f"源群: {SOURCE_GROUP} → 目标群: {TARGET_GROUP}")
    
    uri = "ws://127.0.0.1:6700/ws"
    async with websockets.connect(uri) as websocket:
        print("已连接到go-cqhttp，开始监听消息...")
        while True:
            try:
                data = await websocket.recv()
                event = json.loads(data)
                await handle_event(event)
            except Exception as e:
                print(f"处理事件出错: {e}")
                await asyncio.sleep(1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n工具已停止")
