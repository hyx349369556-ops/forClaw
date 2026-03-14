#!/usr/bin/env python3
import requests
import json
from datetime import datetime

# 配置：把下面的webhook地址换成你在群里添加机器人得到的地址
CONFIG = {
    "source_group": "1081205709",  # 源群号
    "target_webhook": "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=你的webhook密钥",  # 替换成你的
    "forward_settings": {
        "show_sender": True,
        "show_time": True,
        "show_source": True
    }
}

def send_via_webhook(content):
    """通过webhook发送消息到群"""
    headers = {"Content-Type": "application/json"}
    data = {
        "msgtype": "text",
        "text": {
            "content": content
        }
    }
    
    try:
        response = requests.post(CONFIG["target_webhook"], headers=headers, json=data, timeout=10)
        return response.status_code == 200 and response.json().get("errcode") == 0
    except Exception as e:
        print(f"发送失败: {e}")
        return False

def build_forward_content(message):
    """构建转发消息内容"""
    settings = CONFIG["forward_settings"]
    parts = []
    
    if settings["show_source"]:
        parts.append(f"📩 来自群：{CONFIG['source_group']}")
    
    if settings["show_sender"]:
        parts.append(f"👤 发送者：{message.get('sender_name', '未知用户')}({message.get('sender_id', '')})")
    
    if settings["show_time"]:
        parts.append(f"⏰ 时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    parts.append("")
    parts.append(message.get("content", ""))
    
    return "\n".join(parts)

def handle_message(message):
    """处理收到的消息"""
    # 检查是否是源群的消息
    if message.get("group_id") != CONFIG["source_group"]:
        return False
    
    # 构建内容并发送
    forward_content = build_forward_content(message)
    success = send_via_webhook(forward_content)
    
    if success:
        print(f"[{datetime.now()}] 转发成功：{message.get('sender_name')} 的消息")
    else:
        print(f"[{datetime.now()}] 转发失败")
    
    return success

# 测试功能
if __name__ == "__main__":
    print("Webhook转发工具测试")
    test_msg = {
        "sender_name": "测试用户",
        "sender_id": "123456",
        "content": "这是一条测试转发消息，如果收到说明配置成功！🎉"
    }
    
    success = handle_message(test_msg)
    if success:
        print("✅ 测试消息发送成功！请检查目标群是否收到")
    else:
        print("❌ 测试失败，请检查webhook地址是否正确")
