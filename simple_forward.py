#!/usr/bin/env python3
import subprocess
import json
import time
from datetime import datetime

# 配置
SOURCE_GROUP = "1081205709"  # 源群
TARGET_GROUP = "1083478726"  # 目标群

def send_to_group(group_id, message):
    """发送消息到QQ群"""
    try:
        cmd = [
            "openclaw", "message", "send",
            "--channel", "qqbot",
            "--target", f"group:{group_id}",
            "--message", message
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        print(f"发送结果: {result.returncode}, {result.stdout}, {result.stderr}")
        return result.returncode == 0
    except Exception as e:
        print(f"发送失败: {e}")
        return False

def main():
    print(f"启动简单转发工具：{SOURCE_GROUP} → {TARGET_GROUP}")
    
    # 先测试发送
    test_msg = f"🔧 转发工具启动测试 {datetime.now().strftime('%H:%M:%S')}"
    print(f"发送测试消息到目标群: {test_msg}")
    success = send_to_group(TARGET_GROUP, test_msg)
    
    if success:
        print("✅ 测试消息发送成功！")
    else:
        print("❌ 测试消息发送失败，请检查机器人是否在目标群里，并且有发送消息权限")
    
    # 监听消息（这里用简化方式，实际生产可以用webhook）
    while True:
        # 这里可以接入消息订阅，现在先保持运行
        time.sleep(60)

if __name__ == "__main__":
    main()
