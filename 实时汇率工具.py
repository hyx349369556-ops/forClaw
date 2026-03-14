#!/usr/bin/env python3
"""
实时获取离岸人民币汇率
"""
import requests
from datetime import datetime

def get_cny_rate():
    """获取实时离岸人民币汇率"""
    try:
        # 用新浪财经实时接口
        url = "https://hq.sinajs.cn/list=fx_susdcny"
        headers = {"Referer": "https://finance.sina.com.cn"}
        response = requests.get(url, headers=headers, timeout=10)
        data = response.text
        
        # 解析数据
        parts = data.split('"')[1].split(',')
        rate = float(parts[1])
        change = float(parts[3])
        time = parts[-2]
        
        return {
            "rate": round(rate, 4),
            "change": round(change, 4),
            "time": time,
            "status": "success"
        }
    except Exception as e:
        print(f"获取汇率失败: {e}")
        # 备用接口
        try:
            url = "https://api.exchangerate-api.com/v4/latest/USD"
            response = requests.get(url, timeout=10)
            data = response.json()
            rate = data["rates"]["CNY"]
            return {
                "rate": round(rate, 4),
                "change": 0,
                "time": datetime.now().strftime("%H:%M:%S"),
                "status": "success"
            }
        except:
            return {"status": "failed"}

if __name__ == "__main__":
    rate_info = get_cny_rate()
    if rate_info["status"] == "success":
        print(f"💱 实时离岸人民币汇率：{rate_info['rate']}")
        print(f"📈 涨跌幅：{'+' if rate_info['change'] >=0 else ''}{rate_info['change']}")
        print(f"⏰ 更新时间：{rate_info['time']}")
    else:
        print("获取汇率失败，请稍后重试")
