#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
盘后指数五周均线复盘脚本
每个工作日15:30自动运行，生成指数均线报告
"""

import tushare as ts
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List

# 初始化Tushare
pro = ts.pro_api()

# 指数配置
INDEX_CONFIG = [
    {"code": "000001.SH", "name": "上证指数"},
    {"code": "399001.SZ", "name": "深证成指"},
    {"code": "399006.SZ", "name": "创业板指"},
    {"code": "000016.SH", "name": "上证50"},
    {"code": "000300.SH", "name": "沪深300"},
    {"code": "000905.SH", "name": "中证500"},
    {"code": "881001.WI", "name": "万得全A"}, # 万得全A和平均股价走势高度一致，更具参考意义
]

def get_week_ma(ts_code: str, ma_period: int = 5) -> Dict:
    """获取指数的周线均线数据"""
    try:
        # 直接获取周线数据
        end_date = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')  # 取昨日数据，因为今日还没收盘
        start_date = (datetime.now() - timedelta(days=180)).strftime('%Y%m%d')
        
        # 改用日线接口获取数据
        df_daily = pro.index_daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
        if df_daily.empty:
            # 尝试用普通股票日线接口
            df_daily = pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
        # 特殊处理平均股价指数
        if df_daily.empty and '880003' in ts_code:
            df_daily = pro.query('index_daily', ts_code='880003', start_date=start_date, end_date=end_date)
        
        df_daily = df_daily.sort_values('trade_date', ascending=True).reset_index(drop=True)
        
        if len(df_daily) < 30:  # 至少需要30个交易日
            return {"error": "数据不足"}
        
        # 手动计算周线
        df_daily['week'] = pd.to_datetime(df_daily['trade_date']).dt.strftime('%Y%W')
        df_weekly = df_daily.groupby('week').agg({
            'trade_date': 'last',
            'close': 'last',
            'high': 'max',
            'low': 'min',
            'vol': 'sum'
        }).sort_values('trade_date', ascending=True).reset_index(drop=True)
        
        if len(df_weekly) < 10:  # 至少需要10周的数据
            return {"error": "数据不足"}
        
        # 计算周线MA
        df_weekly[f'ma{ma_period}'] = df_weekly['close'].rolling(window=ma_period).mean()
        
        # 获取最新数据
        latest = df_weekly.iloc[-1]
        prev = df_weekly.iloc[-2]
        
        current_price = latest['close']
        ma5 = latest[f'ma{ma_period}']
        ma5_prev = prev[f'ma{ma_period}']
        
        # 计算偏离度
        deviation = (current_price - ma5) / ma5 * 100
        # 均线方向
        ma_trend = "向上" if ma5 > ma5_prev else "向下" if ma5 < ma5_prev else "走平"
        # 价格位置
        price_position = "上方" if current_price > ma5 else "下方" if current_price < ma5 else "持平"
        
        return {
            "current_price": round(current_price, 2),
            "ma5": round(ma5, 2),
            "deviation": round(deviation, 2),
            "ma_trend": ma_trend,
            "price_position": price_position,
            "week_change": round((current_price / prev['close'] - 1) * 100, 2)
        }
        
    except Exception as e:
        return {"error": str(e)}

def generate_report() -> str:
    """生成指数均线复盘报告"""
    report = f"""
📊 【盘后指数五周均线复盘报告】
📅 日期：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
================================================================
{'指数名称':<8} {'当前点位':<10} {'5周均线':<10} {'偏离度(%)':<10} {'均线方向':<8} {'价格位置':<8} {'周涨幅(%)':<10}
----------------------------------------------------------------
"""
    
    total_above = 0
    total_trend_up = 0
    
    for index in INDEX_CONFIG:
        data = get_week_ma(index['code'])
        if "error" in data:
            line = f"{index['name']:<8} {'-':<10} {'-':<10} {'-':<10} {'-':<8} {'-':<8} {'-':<10}\n"
        else:
            line = f"{index['name']:<8} {data['current_price']:<10} {data['ma5']:<10} {data['deviation']:<10} {data['ma_trend']:<8} {data['price_position']:<8} {data['week_change']:<10}\n"
            if data['price_position'] == "上方":
                total_above += 1
            if data['ma_trend'] == "向上":
                total_trend_up += 1
        report += line
    
    report += "----------------------------------------------------------------\n"
    report += f"📈 大盘统计：{total_above}/6个指数在5周均线上方，{total_trend_up}/6个指数均线向上\n"
    
    # 市场判断
    if total_above >= 5 and total_trend_up >=4:
        report += "💹 市场状态：强势，多头行情，建议积极参与\n"
    elif total_above >=3 and total_trend_up >=2:
        report += "⚖️ 市场状态：震荡，结构性行情，建议精选个股\n"
    else:
        report += "⚠️ 市场状态：弱势，空头行情，建议谨慎操作\n"
    
    return report

if __name__ == "__main__":
    report = generate_report()
    print(report)
    
    # 保存报告
    today = datetime.now().strftime('%Y-%m-%d')
    save_path = f"/root/.openclaw/workspace/reports/index_ma_{today}.md"
    with open(save_path, 'w', encoding='utf-8') as f:
        f.write(report)
    print(f"报告已保存到：{save_path}")
