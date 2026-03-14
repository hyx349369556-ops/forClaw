#!/usr/bin/env python3
"""
稳定版A股盘前资讯工具
使用新浪财经、同花顺等稳定公开接口
"""
import requests
import re
from datetime import datetime
import json

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

KEYWORDS = {
    "宏观": ["央行", "证监会", "国务院", "财政部", "降准", "降息", "印花税", "GDP", "CPI", "PPI"],
    "市场": ["A股", "港股", "美股", "IPO", "退市", "融资", "北向资金", "南向资金"],
    "行业": ["新能源", "半导体", "AI", "人工智能", "芯片", "光伏", "储能", "新能源车", "医药", "消费"],
    "公司": ["业绩", "公告", "合同", "收购", "重组", "减持", "解禁", "处罚"]
}

def fetch_sina_news():
    """获取新浪财经要闻"""
    try:
        url = "https://news.sina.com.cn/roll/index.d.html?cid=56995"
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.encoding = "utf-8"
        html = response.text
        
        # 提取新闻
        pattern = re.compile(r'<a href="(.*?)" target="_blank">(.*?)</a>.*?<span>(.*?)</span>')
        matches = pattern.findall(html)
        
        news = []
        for url, title, time in matches[:20]:
            news.append({
                "time": time.strip(),
                "title": title.strip(),
                "url": url.strip(),
                "source": "新浪财经"
            })
        return news
    except Exception as e:
        print(f"新浪财经获取失败: {e}")
        return []

def fetch_eastmoney_news():
    """获取东方财富网要闻"""
    try:
        url = "https://np-anotice.eastmoney.com/api/qt/stock/getNewsList?pageSize=20&pageIndex=1&type=0"
        response = requests.get(url, headers=HEADERS, timeout=15)
        data = response.json()
        
        news = []
        for item in data.get("data", []):
            title = item.get("title", "")
            time = item.get("publish_time", "")[:16]
            news.append({
                "time": time,
                "title": title,
                "url": item.get("notice_url", ""),
                "source": "东方财富"
            })
        return news
    except Exception as e:
        print(f"东方财富获取失败: {e}")
        return []

def fetch_tencent_news():
    """获取腾讯财经要闻"""
    try:
        url = "https://finance.qq.com/interface/rollnews/getList?c=3&page=1&num=20"
        response = requests.get(url, headers=HEADERS, timeout=15)
        data = response.json()
        
        news = []
        for item in data.get("data", {}).get("list", []):
            title = item.get("title", "")
            time = datetime.fromtimestamp(item.get("pub_time", 0)).strftime("%m-%d %H:%M")
            news.append({
                "time": time,
                "title": title,
                "url": item.get("url", ""),
                "source": "腾讯财经"
            })
        return news
    except Exception as e:
        print(f"腾讯财经获取失败: {e}")
        return []

def filter_important(news_list):
    """筛选重要新闻"""
    important = []
    seen = set()
    
    for news in news_list:
        title = news["title"]
        if title in seen:
            continue
        seen.add(title)
        
        # 匹配关键词
        for category, kws in KEYWORDS.items():
            if any(kw in title for kw in kws):
                news["category"] = category
                important.append(news)
                break
    
    return important[:15]

def build_report(news_list):
    """生成资讯报告"""
    today = datetime.now().strftime("%Y-%m-%d")
    report = [
        f"📈 A股盘前重要资讯 {today}",
        "=" * 30,
        ""
    ]
    
    # 按分类排序
    categories = {"宏观": [], "市场": [], "行业": [], "公司": []}
    for news in news_list:
        categories[news["category"]].append(news)
    
    for cat, items in categories.items():
        if items:
            report.append(f"🔹 {cat}要闻：")
            for i, news in enumerate(items[:5], 1):
                report.append(f"{i}. [{news['time']}] {news['title']}")
            report.append("")
    
    report.append("💡 投资有风险，入市需谨慎~")
    return "\n".join(report)

def send_qq_msg(content):
    """发送QQ消息"""
    try:
        import subprocess
        cmd = [
            "openclaw", "message", "send",
            "--channel", "qqbot",
            "--target", "A542A4E92165E4B6A608072538B5CF04",
            "--message", content
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return result.returncode == 0
    except Exception as e:
        print(f"发送失败: {e}")
        return False

def main():
    print("开始获取A股资讯...")
    all_news = []
    
    # 多数据源获取
    all_news.extend(fetch_sina_news())
    all_news.extend(fetch_eastmoney_news())
    all_news.extend(fetch_tencent_news())
    
    if not all_news:
        print("未获取到任何新闻")
        return
    
    # 筛选重要新闻
    important = filter_important(all_news)
    
    if not important:
        print("暂无重要新闻")
        return
    
    # 生成报告
    report = build_report(important)
    print(report)
    
    # 发送
    success = send_qq_msg(report)
    if success:
        print("资讯推送成功！")
    else:
        print("推送失败，将直接显示内容：")
        print(report)

if __name__ == "__main__":
    main()
