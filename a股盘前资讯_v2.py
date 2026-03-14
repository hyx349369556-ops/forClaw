#!/usr/bin/env python3
"""
A股盘前重要资讯自动搜集工具 v2
更稳定的数据源，无需翻墙
"""
import requests
import json
from datetime import datetime
import re

# 配置
PUSH_TARGET = "A542A4E92165E4B6A608072538B5CF04"
PUSH_CHANNEL = "qqbot"

# 稳定的国内数据源
SOURCES = [
    {
        "name": "新浪财经-要闻",
        "url": "https://news.sina.com.cn/roll/index.d.html?cid=56995",
        "parser": "sina"
    },
    {
        "name": "东方财富-实时快讯",
        "url": "https://np-listapi.eastmoney.com/front/news/getList?type=0&pageIndex=1&pageSize=20",
        "parser": "eastmoney"
    },
    {
        "name": "同花顺-财经头条",
        "url": "https://news.10jqka.com.cn/tapp/headline.html",
        "parser": "ths"
    }
]

KEYWORDS = {
    "宏观政策": ["央行", "证监会", "国务院", "财政部", "降准", "降息", "加息", "印花税", "IPO", "退市", "注册制"],
    "行业动态": ["新能源", "半导体", "AI", "人工智能", "芯片", "光伏", "风电", "储能", "新能源车", "生物医药", "消费", "金融", "地产"],
    "公司大事": ["业绩大增", "签署重大合同", "获得补贴", "政策支持", "技术突破", "被调查", "处罚", "减持", "解禁", "退市风险"]
}

def fetch_eastmoney():
    """获取东方财富快讯"""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        response = requests.get(SOURCES[1]["url"], headers=headers, timeout=10)
        data = response.json()
        news = []
        for item in data.get("data", []):
            title = item.get("title", "")
            content = item.get("digest", "")
            full_content = title + " " + content
            time_str = item.get("showTime", "")
            news.append({
                "time": time_str,
                "content": full_content,
                "source": "东方财富"
            })
        return news
    except Exception as e:
        print(f"获取东方财富数据失败: {e}")
        return []

def fetch_sina_news():
    """获取新浪财经新闻"""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        response = requests.get(SOURCES[0]["url"], headers=headers, timeout=10)
        response.encoding = "utf-8"
        html = response.text
        
        # 简单解析新闻列表
        pattern = re.compile(r'<div class="c_tit">.*?<a href=".*?" target="_blank">(.*?)</a>.*?<span class="c_time">(.*?)</span>', re.S)
        matches = pattern.findall(html)
        
        news = []
        for title, time_str in matches[:20]:
            title = title.strip()
            time_str = time_str.strip()
            news.append({
                "time": time_str,
                "content": title,
                "source": "新浪财经"
            })
        return news
    except Exception as e:
        print(f"获取新浪财经数据失败: {e}")
        return []

def filter_important_news(news_list):
    """筛选重要新闻"""
    important = []
    for news in news_list:
        content = news["content"]
        # 过滤短内容
        if len(content) < 10:
            continue
        # 匹配关键词
        for category, keywords in KEYWORDS.items():
            if any(kw in content for kw in keywords):
                news["category"] = category
                important.append(news)
                break
    # 去重
    seen = set()
    unique = []
    for news in important:
        if news["content"] not in seen:
            seen.add(news["content"])
            unique.append(news)
    return unique[:12]  # 最多12条

def build_report(news_list):
    """构建资讯报告"""
    today = datetime.now().strftime("%Y-%m-%d %H:%M")
    report = [
        f"📈 A股重要资讯 {today}",
        "=" * 30,
        ""
    ]
    
    if not news_list:
        report.append("😅 暂时没有特别重要的新闻")
        return "\n".join(report)
    
    # 按分类展示
    categories = {}
    for news in news_list:
        cat = news["category"]
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(news)
    
    for cat, items in categories.items():
        report.append(f"🔹 {cat}：")
        for i, news in enumerate(items[:4], 1):  # 每个分类最多4条
            report.append(f"{i}. [{news['time']}] {news['content']}")
        report.append("")
    
    report.append("💡 投资有风险，入市需谨慎~")
    return "\n".join(report)

def main():
    print("开始搜集资讯...")
    
    all_news = []
    all_news.extend(fetch_sina_news())
    all_news.extend(fetch_eastmoney())
    
    if not all_news:
        print("未获取到新闻")
        return "未获取到新闻"
    
    important = filter_important_news(all_news)
    report = build_report(important)
    print(report)
    return report

if __name__ == "__main__":
    print(main())
