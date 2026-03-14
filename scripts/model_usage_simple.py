#!/usr/bin/env python3
"""
轻量版大模型调用统计工具
通过监控模型API调用实现统计
"""
import time
import json
import os
from datetime import datetime, timedelta
from collections import defaultdict
import redis
import sys
sys.path.append("/root/.openclaw/workspace")
from common.redis_cache import cache

# 统计数据存储键
STATS_KEY_PREFIX = "model_usage:"

def record_call(model: str, input_tokens: int, output_tokens: int, user_id: str = "default"):
    """
    记录一次模型调用
    可以在API调用处埋点调用此函数
    """
    date = datetime.now().strftime("%Y-%m-%d")
    hour = datetime.now().strftime("%H")
    
    # 日统计
    day_key = f"{STATS_KEY_PREFIX}day:{date}"
    cache.client.hincrby(day_key, "total_calls", 1)
    cache.client.hincrby(day_key, "input_tokens", input_tokens)
    cache.client.hincrby(day_key, "output_tokens", output_tokens)
    cache.client.hincrby(day_key, f"model:{model}", 1)
    
    # 小时统计
    hour_key = f"{STATS_KEY_PREFIX}hour:{date}:{hour}"
    cache.client.hincrby(hour_key, "total_calls", 1)
    cache.client.hincrby(hour_key, "input_tokens", input_tokens)
    cache.client.hincrby(hour_key, "output_tokens", output_tokens)
    
    # 用户统计
    user_key = f"{STATS_KEY_PREFIX}user:{user_id}:{date}"
    cache.client.hincrby(user_key, "total_calls", 1)
    
    # 设置过期时间，保留30天
    cache.expire(day_key, 3600 * 24 * 30)
    cache.expire(hour_key, 3600 * 24 * 7)
    cache.expire(user_key, 3600 * 24 * 30)
    
    print(f"已记录调用: {model}, 输入{input_tokens}Token, 输出{output_tokens}Token")

def get_daily_stats(date: str = None) -> dict:
    """
    获取日统计数据
    """
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    
    day_key = f"{STATS_KEY_PREFIX}day:{date}"
    stats = cache.client.hgetall(day_key)
    
    if not stats:
        return {
            "date": date,
            "total_calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "model_stats": {}
        }
    
    # 解析数据
    total_calls = int(stats.get("total_calls", 0))
    input_tokens = int(stats.get("input_tokens", 0))
    output_tokens = int(stats.get("output_tokens", 0))
    
    # 提取模型统计
    model_stats = {}
    for key, value in stats.items():
        if key.startswith("model:"):
            model_name = key.replace("model:", "")
            model_stats[model_name] = int(value)
    
    return {
        "date": date,
        "total_calls": total_calls,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "model_stats": model_stats
    }

def generate_report(date: str = None) -> str:
    """
    生成统计报告
    """
    stats = get_daily_stats(date)
    date = stats["date"]
    
    text = f"📊 {date} 大模型调用统计报告\n"
    text += "=" * 40 + "\n\n"
    
    text += "📈 总览统计:\n"
    text += f"- 总调用次数: {stats['total_calls']} 次\n"
    text += f"- 总Token消耗: {stats['total_tokens']:,}\n"
    text += f"  - 输入Token: {stats['input_tokens']:,}\n"
    text += f"  - 输出Token: {stats['output_tokens']:,}\n"
    
    if stats['total_calls'] > 0:
        avg = round(stats['total_tokens'] / stats['total_calls'], 2)
        text += f"- 单次调用平均Token: {avg}\n"
    
    if stats["model_stats"]:
        text += "\n🤖 模型分布统计:\n"
        for model, count in sorted(stats["model_stats"].items(), key=lambda x: x[1], reverse=True):
            percent = round(count / stats["total_calls"] * 100, 1)
            text += f"- {model}: {count} 次 ({percent}%)\n"
    
    text += "\n💡 统计从今日部署后开始记录，历史数据需要重新导入\n"
    
    return text

def main():
    import argparse
    parser = argparse.ArgumentParser(description="大模型调用统计工具")
    parser.add_argument("--date", type=str, help="统计日期，格式YYYY-MM-DD，默认今日")
    parser.add_argument("--record", action="store_true", help="记录测试调用")
    parser.add_argument("--model", type=str, default="arkcode/ark-code-latest", help="测试调用的模型名")
    parser.add_argument("--input-tokens", type=int, default=1000, help="测试输入Token数")
    parser.add_argument("--output-tokens", type=int, default=500, help="测试输出Token数")
    
    args = parser.parse_args()
    
    if args.record:
        record_call(args.model, args.input_tokens, args.output_tokens)
        print("测试调用记录完成")
    else:
        report = generate_report(args.date)
        print(report)

if __name__ == "__main__":
    main()
