#!/usr/bin/env python3
"""
A股盘前重要资讯自动搜集工具
功能：每天早上8:30自动汇总A股盘前重要信息，包括宏观政策、行业动态、公司公告、外围市场等
推送方式：QQ消息/群消息
"""
import requests
import json
from datetime import datetime, timedelta
import re

# 配置
PUSH_TARGET = "A542A4E92165E4B6A608072538B5CF04"  # 推送目标QQ号/群号
PUSH_CHANNEL = "qqbot"
SOURCES = [
    "https://api.jinse.com/v4/flash/lite?limit=20&reading=false",  # 金十财经快讯
    "https://www.cls.cn/api/swiper?app=CailianpressWeb&os=web&sv=7.7.5",  # 财联社要闻
    "https://api.eastmoney.com/qt/v3/getnewslist?type=0&pageindex=1&pagesize=20",  # 东方财富网公告
]

KEYWORDS = {
    "重要": ["央行", "证监会", "国务院", "财政部", "降准", "降息", "加息", "印花税", "IPO", "退市", "科创板", "创业板", "北交所"],
    "行业": ["新能源", "半导体", "AI", "人工智能", "芯片", "光伏", "风电", "储能", "新能源汽车", "生物医药", "消费", "金融", "地产"],
    "利好": ["利好", "业绩大增", "签署重大合同", "获得补贴", "政策支持", "技术突破"],
    "利空": ["利空", "业绩亏损", "被调查", "处罚", "减持", "解禁", "退市风险"]
}

def fetch_jinshi():
    """获取金十财经快讯"""
    try:
        response = requests.get(SOURCES[0], timeout=10)
        data = response.json()
        news = []
        for item in data.get("data", []):
            content = item.get("content", "")
            time = datetime.fromtimestamp(item.get("created_at", 0)).strftime("%H:%M")
            news.append({"time": time, "content": content, "source": "金十财经"})
        return news
    except Exception as e:
        print(f"获取金十数据失败: {e}")
        return []

def fetch_cailian():
    """获取财联社要闻"""
    try:
        response = requests.get(SOURCES[1], timeout=10)
        data = response.json()
        news = []
        for item in data.get("data", []):
            content = item.get("title", "") + " " + item.get("description", "")
            time = datetime.fromtimestamp(item.get("ctime", 0)).strftime("%H:%M")
            news.append({"time": time, "content": content, "source": "财联社"})
        return news
    except Exception as e:
        print(f"获取财联社数据失败: {e}")
        return []

def fetch_eastmoney():
    """获取东方财富公告"""
    try:
        response = requests.get(SOURCES[2], timeout=10)
        data = response.json()
        news = []
        for item in data.get("data", []):
            content = item.get("title", "")
            time = item.get("time", "")
            news.append({"time": time, "content": content, "source": "东方财富"})
        return news
    except Exception as e:
        print(f"获取东方财富数据失败: {e}")
        return []

def filter_important_news(news_list):
    """筛选重要新闻"""
    important = []
    for news in news_list:
        content = news["content"]
        # 检查是否包含关键词
        for category, keywords in KEYWORDS.items():
            if any(kw in content for kw in keywords):
                news["category"] = category
                important.append(news)
                break
    # 去重
    seen = set()
    unique_news = []
    for news in important:
        if news["content"] not in seen:
            seen.add(news["content"])
            unique_news.append(news)
    return unique_news[:15]  # 最多返回15条

def build_report(news_list):
    """构建盘前资讯报告"""
    today = datetime.now().strftime("%Y-%m-%d")
    report = [
        f"📈 A股盘前重要资讯 {today}",
        "=" * 30,
        ""
    ]
    
    # 按分类整理
    categories = {"重要": [], "行业": [], "利好": [], "利空": []}
    for news in news_list:
        categories[news["category"]].append(news)
    
    for category, items in categories.items():
        if items:
            report.append(f"🔹 {category}新闻：")
            for i, news in enumerate(items[:5], 1):  # 每个分类最多5条
                report.append(f"{i}. [{news['time']}] {news['content']}")
            report.append("")
    
    report.append("💡 以上信息仅供参考，投资有风险，入市需谨慎~")
    return "\n".join(report)

def push_report(report):
    """推送报告"""
    try:
        import subprocess
        cmd = [
            "openclaw", "message", "send",
            "--channel", PUSH_CHANNEL,
            "--target", PUSH_TARGET,
            "--message", report
        ]
        subprocess.run(cmd, check=True, timeout=10)
        print("资讯推送成功")
        return True
    except Exception as e:
        print(f"推送失败: {e}")
        return False

def main():
    """主函数"""
    print("开始搜集盘前资讯...")
    
    # 获取所有来源新闻
    all_news = []
    all_news.extend(fetch_jinshi())
    all_news.extend(fetch_cailian())
    all_news.extend(fetch_eastmoney())
    
    if not all_news:
        print("没有获取到任何新闻")
        return
    
    # 筛选重要新闻
    important_news = filter_important_news(all_news)
    
    if not important_news:
        print("没有重要新闻")
        return
    
    # 构建报告
    report = build_report(important_news)
    print(report)
    
    # 推送
    push_report(report)

if __name__ == "__main__":
    main()
