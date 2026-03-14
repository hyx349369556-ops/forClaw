#!/usr/bin/env python3
"""
大模型调用日志采集器
自动解析OpenClaw会话日志，统计模型调用情况
"""
import os
import json
import time
import glob
from datetime import datetime, timedelta
import sys
sys.path.append("/root/.openclaw/workspace")
from common.redis_cache import cache

SESSIONS_DIR = "/root/.openclaw/agents/main/sessions/"
LAST_PROCESSED_FILE = "/root/.openclaw/workspace/data/model_usage/last_processed.json"

os.makedirs(os.path.dirname(LAST_PROCESSED_FILE), exist_ok=True)

def load_last_processed():
    """加载上次处理的位置"""
    if os.path.exists(LAST_PROCESSED_FILE):
        with open(LAST_PROCESSED_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {"last_file": "", "last_line": 0, "last_time": 0}

def save_last_processed(last_file, last_line, last_time):
    """保存处理位置"""
    data = {
        "last_file": last_file,
        "last_line": last_line,
        "last_time": last_time
    }
    with open(LAST_PROCESSED_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def parse_session_log(file_path, start_line=0):
    """解析会话日志文件，提取模型调用记录"""
    records = []
    current_line = 0
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                current_line += 1
                if current_line <= start_line:
                    continue
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    # 提取模型调用记录
                    if data.get("type") == "message" and data.get("message", {}).get("role") == "assistant":
                        msg = data.get("message", {})
                        if "model" in msg and "usage" in msg:
                            model = msg.get("model", "unknown")
                            usage = msg.get("usage", {})
                            input_tokens = usage.get("input", usage.get("prompt_tokens", usage.get("input_tokens", 0)))
                            output_tokens = usage.get("output", usage.get("completion_tokens", usage.get("output_tokens", 0)))
                            total_tokens = usage.get("totalTokens", usage.get("total_tokens", input_tokens + output_tokens))
                            # 解析时间戳
                            ts = data.get("timestamp", msg.get("timestamp", time.time()))
                            if isinstance(ts, str):
                                # ISO格式时间字符串
                                try:
                                    dt = datetime.fromisoformat(ts.replace('Z', '+00:00'))
                                    timestamp = dt.timestamp()
                                except:
                                    timestamp = time.time()
                            else:
                                timestamp = ts
                        
                        if total_tokens > 0:  # 只记录有Token消耗的调用
                            records.append({
                                "model": model,
                                "input_tokens": input_tokens,
                                "output_tokens": output_tokens,
                                "total_tokens": total_tokens,
                                "timestamp": timestamp
                            })
                            
                except json.JSONDecodeError:
                    continue
    except Exception as e:
        print(f"解析文件失败 {file_path}: {str(e)}")
    
    return records, current_line

def record_usage(records):
    """记录调用统计到Redis"""
    for record in records:
        date = datetime.fromtimestamp(record["timestamp"]).strftime("%Y-%m-%d")
        hour = datetime.fromtimestamp(record["timestamp"]).strftime("%H")
        
        # 日统计
        day_key = f"model_usage:day:{date}"
        cache.client.hincrby(day_key, "total_calls", 1)
        cache.client.hincrby(day_key, "input_tokens", record["input_tokens"])
        cache.client.hincrby(day_key, "output_tokens", record["output_tokens"])
        cache.client.hincrby(day_key, f"model:{record['model']}", 1)
        
        # 小时统计
        hour_key = f"model_usage:hour:{date}:{hour}"
        cache.client.hincrby(hour_key, "total_calls", 1)
        cache.client.hincrby(hour_key, "input_tokens", record["input_tokens"])
        cache.client.hincrby(hour_key, "output_tokens", record["output_tokens"])
        
        # 设置过期时间
        cache.expire(day_key, 3600 * 24 * 30)  # 保留30天
        cache.expire(hour_key, 3600 * 24 * 7)  # 保留7天
    
    print(f"成功记录{len(records)}条模型调用记录")

def main():
    last_processed = load_last_processed()
    last_file = last_processed["last_file"]
    last_line = last_processed["last_line"]
    last_time = last_processed["last_time"]
    
    # 获取所有会话文件，按修改时间排序
    session_files = glob.glob(os.path.join(SESSIONS_DIR, "*.jsonl"))
    session_files.sort(key=lambda x: os.path.getmtime(x))
    
    total_records = 0
    
    for file_path in session_files:
        file_mtime = os.path.getmtime(file_path)
        # 只处理上次处理之后修改的文件
        if file_mtime < last_time and file_path != last_file:
            continue
        
        # 解析文件
        if file_path == last_file:
            records, current_line = parse_session_log(file_path, last_line)
        else:
            records, current_line = parse_session_log(file_path, 0)
        
        if records:
            record_usage(records)
            total_records += len(records)
        
        # 更新处理位置
        save_last_processed(file_path, current_line, file_mtime)
    
    if total_records > 0:
        print(f"本次共处理{total_records}条模型调用记录")
    else:
        print("没有新的模型调用记录")

if __name__ == "__main__":
    main()
