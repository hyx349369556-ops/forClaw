#!/usr/bin/env python3
"""
@机器人自动转发脚本
使用方法：在源群1081205709里 @机器人 + 要转发的内容，会自动转发到目标群1083478726
"""
import re
from datetime import datetime

# 配置
SOURCE_GROUP = "1081205709"
TARGET_GROUP = "1083478726"
BOT_NAME = "你的机器人昵称"  # 替换成你的机器人在群里的昵称

def handle_message(message):
    """处理收到的消息"""
    # 只处理源群的消息
    if message.get("group_id") != SOURCE_GROUP:
        return False
    
    content = message.get("content", "")
    sender = message.get("sender_name", "未知用户")
    
    # 检查是否@了机器人
    if not re.search(f"@{BOT_NAME}|@&lt;{BOT_NAME}&gt;", content):
        return False
    
    # 去除@标记，提取要转发的内容
    forward_content = re.sub(f"@{BOT_NAME}(\\s+)?|@&lt;{BOT_NAME}&gt;(\\s+)?", "", content).strip()
    
    if not forward_content:
        return "请在@我后面加上要转发的内容哦~"
    
    # 构建转发消息
    final_content = f"📩 来自群【{SOURCE_GROUP}】的转发\n👤 {sender}\n⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n{forward_content}"
    
    # 转发到目标群（用被动回复方式，不需要主动消息权限）
    return {
        "forward": True,
        "target": TARGET_GROUP,
        "content": final_content,
        "reply": f"✅ 已帮你转发到群【{TARGET_GROUP}】啦~"
    }

# 测试
if __name__ == "__main__":
    test_msg = {
        "group_id": SOURCE_GROUP,
        "sender_name": "测试用户",
        "content": f"@{BOT_NAME} 这是一条测试转发消息"
    }
    result = handle_message(test_msg)
    print("测试结果：", result)
