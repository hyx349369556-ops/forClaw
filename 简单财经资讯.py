#!/usr/bin/env python3
"""
最简单的A股资讯获取工具
用每日经济新闻公开接口，稳定可用
"""
import requests
from datetime import datetime

def get_latest_news():
    """获取最新财经资讯"""
    try:
        # 用免费的每经网接口
        url = "https://api.nbd.com.cn/api/v1/news/list?page=1&pageSize=20&column=1"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        response = requests.get(url, headers=headers, timeout=10)
        data = response.json()
        
        news_list = []
        for item in data.get("data", {}).get("list", []):
            title = item.get("title", "")
            publish_time = item.get("publishTime", "")
            # 只看今天的新闻
            if datetime.now().strftime("%Y-%m-%d") in publish_time:
                news_list.append({
                    "time": publish_time.split(" ")[1][:5],
                    "title": title,
                    "source": "每日经济新闻"
                })
        return news_list[:10]  # 取最新10条
    except Exception as e:
        print(f"获取新闻失败: {e}")
        return []

def build_report(news_list):
    """构建报告"""
    today = datetime.now().strftime("%Y-%m-%d %H:%M")
    report = [
        f"📰 最新财经资讯 {today}",
        "=" * 30,
        ""
    ]
    
    if not news_list:
        report.append("暂时没有最新资讯")
    else:
        for i, news in enumerate(news_list, 1):
            report.append(f"{i}. [{news['time']}] {news['title']}")
    
    report.append("\n💡 信息仅供参考")
    return "\n".join(report)

if __name__ == "__main__":
    news = get_latest_news()
    print(build_report(news))
