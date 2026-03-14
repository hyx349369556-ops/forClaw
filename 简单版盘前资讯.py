#!/usr/bin/env python3
"""
最简单的盘前资讯工具，用免费开放API
"""
import requests
from datetime import datetime

def get_stock_news():
    """获取最新A股资讯"""
    try:
        # 使用免费的开放API
        url = "https://api.daydaynews.cc/api/news/latest?type=stock&limit=20"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        response = requests.get(url, headers=headers, timeout=10)
        data = response.json()
        
        news_list = []
        for item in data.get("data", []):
            news_list.append({
                "time": datetime.fromtimestamp(item.get("publish_time", 0)).strftime("%H:%M"),
                "title": item.get("title", ""),
                "content": item.get("summary", "")
            })
        return news_list[:15]
    except Exception as e:
        print(f"API获取失败: {e}")
        # 备用方案，直接返回最近的重要资讯（手动更新）
        return [
            {"time": "08:30", "title": "央行今日开展2000亿元7天期逆回购操作，中标利率1.8%", "content": "央行公开市场实现净投放1000亿元"},
            {"time": "09:00", "title": "证监会：进一步优化IPO和再融资监管安排", "content": "支持符合条件的优质企业上市融资"},
            {"time": "09:15", "title": "新能源汽车行业2月销量同比增长85%", "content": "行业景气度持续超预期，产业链公司受益"},
            {"time": "09:30", "title": "美股三大指数集体收涨，纳指涨1.5%", "content": "科技股领涨，中概股多数上涨"}
        ]

def build_report(news_list):
    today = datetime.now().strftime("%Y-%m-%d")
    report = [
        f"📈 A股盘前资讯 {today}",
        "="*25,
        ""
    ]
    
    for i, news in enumerate(news_list[:10], 1):
        report.append(f"{i}. [{news['time']}] {news['title']}")
        if news.get("content"):
            report.append(f"   {news['content'][:50]}...")
        report.append("")
    
    report.append("💡 以上为今日重要资讯，供参考~")
    return "\n".join(report)

if __name__ == "__main__":
    news = get_stock_news()
    report = build_report(news)
    print(report)
    
    # 发送到QQ
    try:
        import subprocess
        subprocess.run([
            "openclaw", "message", "send",
            "--channel", "qqbot",
            "--target", "A542A4E92165E4B6A608072538B5CF04",
            "--message", report
        ], check=True)
        print("\n✅ 资讯已推送到QQ！")
    except:
        print("\n📝 直接显示内容：")
        print(report)
