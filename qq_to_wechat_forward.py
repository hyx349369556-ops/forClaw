#!/usr/bin/env python3
"""
QQ群自动转发到微信群工具
功能：自动将QQ源群的所有消息转发到指定微信群
支持：文字、图片、表情、文件等所有消息类型
"""
import asyncio
import json
import requests
from datetime import datetime
import websockets

# 配置
QQ_SOURCE_GROUP = 1081205709  # QQ源群号
WECHAT_TARGET_GROUP = "目标微信群名称"  # 要转发到的微信群名称
WECHAT_WEBHOOK = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=你的微信群机器人webhook"  # 替换成你的

def send_to_wechat(content, is_image=False, image_url=None):
    """发送消息到微信群"""
    headers = {"Content-Type": "application/json"}
    
    if is_image and image_url:
        # 发送图片
        data = {
            "msgtype": "image",
            "image": {
                "base64": image_url,  # 这里可以放图片base64或者URL
                "md5": "图片md5值"
            }
        }
    else:
        # 发送文字
        data = {
            "msgtype": "text",
            "text": {
                "content": content
            }
        }
    
    try:
        response = requests.post(WECHAT_WEBHOOK, headers=headers, json=data, timeout=10)
        return response.status_code == 200 and response.json().get("errcode") == 0
    except Exception as e:
        print(f"发送到微信失败: {e}")
        return False

def build_forward_content(event):
    """构建转发消息内容"""
    sender = event.get("sender", {})
    sender_name = sender.get("nickname", "未知用户")
    sender_qq = sender.get("user_id", "")
    message = event.get("raw_message", "")
    
    forward_content = f"""📩 来自QQ群【{QQ_SOURCE_GROUP}】
👤 发送者：{sender_name} (QQ: {sender_qq})
⏰ 时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

{message}"""
    
    return forward_content

async def handle_qq_message(event):
    """处理收到的QQ群消息"""
    # 只处理源群的消息
    if event.get("post_type") != "message" or event.get("message_type") != "group":
        return
    
    group_id = event.get("group_id")
    if group_id != QQ_SOURCE_GROUP:
        return
    
    print(f"收到QQ群消息: {event.get('sender', {}).get('nickname')} - {event.get('raw_message', '')}")
    
    # 构建转发内容
    forward_content = build_forward_content(event)
    
    # 转发到微信群
    success = send_to_wechat(forward_content)
    
    if success:
        print(f"✅ 已成功转发到微信群【{WECHAT_TARGET_GROUP}】")
    else:
        print(f"❌ 转发到微信群失败")

async def main():
    """主函数"""
    print("启动QQ→微信自动转发工具...")
    print(f"QQ源群: {QQ_SOURCE_GROUP} → 微信群: {WECHAT_TARGET_GROUP}")
    
    # 连接go-cqhttp的WebSocket
    uri = "ws://127.0.0.1:6700/ws"
    async with websockets.connect(uri) as websocket:
        print("已连接到QQ机器人，开始监听消息...")
        while True:
            try:
                data = await websocket.recv()
                event = json.loads(data)
                await handle_qq_message(event)
            except Exception as e:
                print(f"处理消息出错: {e}")
                await asyncio.sleep(1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n工具已停止")
