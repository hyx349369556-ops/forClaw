#!/usr/bin/env python3
"""
大模型调用次数统计工具
统计每日调用次数、Token消耗、模型分布等数据
"""
import json
import os
import glob
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Dict, List, Any

# 配置
SESSIONS_DIR = "/root/.openclaw/agents/main/sessions/"
REPORT_SAVE_PATH = "/root/.openclaw/workspace/data/model_usage/"

os.makedirs(REPORT_SAVE_PATH, exist_ok=True)

def load_session_files(date: str = None) -> List[str]:
    """
    加载指定日期的会话文件
    :param date: 日期，格式YYYY-MM-DD，默认今日
    :return: 会话文件路径列表
    """
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    
    # 会话文件修改时间在指定日期内
    session_files = glob.glob(os.path.join(SESSIONS_DIR, "*.jsonl"))
    target_files = []
    
    for file_path in session_files:
        mtime = os.path.getmtime(file_path)
        file_date = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d")
        if file_date == date:
            target_files.append(file_path)
    
    return target_files

def parse_session_file(file_path: str) -> List[Dict[str, Any]]:
    """
    解析单个会话文件，提取模型调用记录
    :param file_path: 会话文件路径
    :return: 调用记录列表
    """
    records = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    # 提取模型调用记录 - 兼容OpenClaw日志格式
                    has_model_call = False
                    model = "unknown"
                    input_tokens = 0
                    output_tokens = 0
                    total_tokens = 0
                    timestamp = 0
                    
                    # 格式1：直接model_call类型
                    if data.get("type") == "model_call":
                        has_model_call = True
                        model = data.get("model", "unknown")
                        input_tokens = data.get("prompt_tokens", data.get("input_tokens", 0))
                        output_tokens = data.get("completion_tokens", data.get("output_tokens", 0))
                        total_tokens = data.get("total_tokens", input_tokens + output_tokens)
                        timestamp = data.get("timestamp", data.get("created_at", 0))
                    
                    # 格式2：assistant消息带model和usage
                    elif data.get("role") == "assistant" and "model" in data:
                        has_model_call = True
                        model = data.get("model", "unknown")
                        usage = data.get("usage", {})
                        input_tokens = usage.get("prompt_tokens", usage.get("input_tokens", 0))
                        output_tokens = usage.get("completion_tokens", usage.get("output_tokens", 0))
                        total_tokens = usage.get("total_tokens", input_tokens + output_tokens)
                        timestamp = data.get("timestamp", data.get("created_at", 0))
                    
                    # 格式3：tool调用结果带model信息
                    elif "model" in data and "usage" in data:
                        has_model_call = True
                        model = data.get("model", "unknown")
                        usage = data.get("usage", {})
                        input_tokens = usage.get("prompt_tokens", 0)
                        output_tokens = usage.get("completion_tokens", 0)
                        total_tokens = usage.get("total_tokens", input_tokens + output_tokens)
                        timestamp = data.get("timestamp", 0)
                    
                    if has_model_call:
                        record = {
                            "timestamp": timestamp,
                            "model": model,
                            "input_tokens": input_tokens,
                            "output_tokens": output_tokens,
                            "total_tokens": total_tokens,
                            "session_id": os.path.basename(file_path).replace(".jsonl", "")
                        }
                        records.append(record)
                        
                except json.JSONDecodeError:
                    continue
    except Exception as e:
        print(f"解析文件失败 {file_path}: {str(e)}")
        import traceback
        traceback.print_exc()
    
    return records

def generate_daily_report(date: str = None) -> Dict[str, Any]:
    """
    生成日报
    :param date: 日期，默认今日
    :return: 统计报告
    """
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    
    # 加载所有相关会话文件
    session_files = load_session_files(date)
    all_records = []
    
    for file_path in session_files:
        records = parse_session_file(file_path)
        all_records.extend(records)
    
    # 统计
    total_calls = len(all_records)
    total_input_tokens = sum(r["input_tokens"] for r in all_records)
    total_output_tokens = sum(r["output_tokens"] for r in all_records)
    total_tokens = sum(r["total_tokens"] for r in all_records)
    
    # 按模型统计
    model_stats = defaultdict(lambda: {
        "calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0
    })
    
    for record in all_records:
        model = record["model"]
        model_stats[model]["calls"] += 1
        model_stats[model]["input_tokens"] += record["input_tokens"]
        model_stats[model]["output_tokens"] += record["output_tokens"]
        model_stats[model]["total_tokens"] += record["total_tokens"]
    
    # 按时段统计
    hourly_stats = defaultdict(int)
    for record in all_records:
        if record["timestamp"]:
            hour = datetime.fromtimestamp(record["timestamp"]).strftime("%H:00")
            hourly_stats[hour] += 1
    
    # 生成报告
    report = {
        "date": date,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "summary": {
            "total_calls": total_calls,
            "total_input_tokens": total_input_tokens,
            "total_output_tokens": total_output_tokens,
            "total_tokens": total_tokens,
            "avg_tokens_per_call": round(total_tokens / total_calls, 2) if total_calls > 0 else 0,
            "unique_models": len(model_stats)
        },
        "model_breakdown": dict(model_stats),
        "hourly_distribution": dict(hourly_stats),
        "session_count": len(session_files)
    }
    
    # 保存报告
    report_file = os.path.join(REPORT_SAVE_PATH, f"{date}_report.json")
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    return report

def format_report_text(report: Dict[str, Any]) -> str:
    """
    格式化报告为文本输出
    """
    date = report["date"]
    summary = report["summary"]
    
    text = f"📊 {date} 大模型调用统计报告\n"
    text += "=" * 40 + "\n\n"
    
    text += "📈 总览统计:\n"
    text += f"- 总调用次数: {summary['total_calls']} 次\n"
    text += f"- 总Token消耗: {summary['total_tokens']:,}\n"
    text += f"  - 输入Token: {summary['total_input_tokens']:,}\n"
    text += f"  - 输出Token: {summary['total_output_tokens']:,}\n"
    text += f"- 单次调用平均Token: {summary['avg_tokens_per_call']}\n"
    text += f"- 使用模型数量: {summary['unique_models']} 种\n"
    text += f"- 活跃会话数: {report['session_count']} 个\n\n"
    
    text += "🤖 模型分布统计:\n"
    for model, stats in sorted(report["model_breakdown"].items(), key=lambda x: x[1]["calls"], reverse=True):
        text += f"- {model}:\n"
        text += f"  调用次数: {stats['calls']} 次 ({round(stats['calls']/summary['total_calls']*100, 1)}%)\n"
        text += f"  总Token: {stats['total_tokens']:,}\n"
    
    if report["hourly_distribution"]:
        text += "\n⏰ 时段分布:\n"
        for hour, count in sorted(report["hourly_distribution"].items()):
            text += f"- {hour}: {count} 次\n"
    
    text += "\n💡 统计仅包含主Agent会话调用，不含子Agent和工具调用\n"
    
    return text

def main():
    import argparse
    parser = argparse.ArgumentParser(description="大模型调用统计工具")
    parser.add_argument("--date", type=str, help="统计日期，格式YYYY-MM-DD，默认今日")
    parser.add_argument("--auto-push", action="store_true", help="自动推送报告到QQ")
    parser.add_argument("--output", choices=["text", "json"], default="text", help="输出格式")
    
    args = parser.parse_args()
    
    # 生成报告
    report = generate_daily_report(args.date)
    
    if args.output == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        text = format_report_text(report)
        print(text)
        
        # 自动推送
        if args.auto_push:
            try:
                import subprocess
                payload = {
                    "channel": "qqbot",
                    "to": "A542A4E92165E4B6A608072538B5CF04",
                    "message": text
                }
                subprocess.run([
                    "curl", "-X", "POST", "http://localhost:11400/api/message/send",
                    "-H", "Content-Type: application/json",
                    "-d", json.dumps(payload, ensure_ascii=False)
                ], capture_output=True, timeout=5)
                print("\n✅ 报告已推送到QQ")
            except Exception as e:
                print(f"\n❌ 推送失败: {str(e)}")

if __name__ == "__main__":
    main()
