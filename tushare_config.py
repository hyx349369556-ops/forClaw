#!/usr/bin/env python3
"""
Tushare股票数据接口配置
Token: 9b09c4658d1b425b301dbb6286dbc44c1d613f6fb8000d1b93fe1bfa
"""
import tushare as ts
import requests
import json

# 配置Token
TOKEN = "9b09c4658d1b425b301dbb6286dbc44c1d613f6fb8000d1b93fe1bfa"

# 初始化
ts.set_token(TOKEN)
pro = ts.pro_api()

def test_connection():
    """测试连接"""
    try:
        # 获取交易日历
        df = pro.trade_cal(exchange='SSE', start_date='20260301', end_date='20260312')
        print("✅ Tushare连接成功！")
        print(f"\n📅 最近交易日：")
        print(df[df['is_open']==1].tail(5).to_string(index=False))
        return True
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        return False

def get_realtime_quotes():
    """获取实时行情 - 使用免费接口"""
    try:
        # 使用sina接口获取实时行情
        df = ts.get_k_data('000001', start='2026-03-01', end='2026-03-12')
        print("\n📈 上证指数最近行情：")
        print(df.tail(5).to_string(index=False))
        return True
    except Exception as e:
        print(f"获取行情失败: {e}")
        return False

def get_stock_basic():
    """获取股票基本信息"""
    try:
        # 获取沪深A股列表
        df = pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,area,industry,list_date')
        print(f"\n📊 股票总数: {len(df)}")
        print("前10只股票:")
        print(df.head(10)[['ts_code','name','industry']].to_string(index=False))
        return True
    except Exception as e:
        print(f"获取股票列表失败: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("Tushare股票数据接口配置")
    print("=" * 50)
    
    if test_connection():
        get_stock_basic()
    
    print("\n" + "=" * 50)
    print("✅ Tushare配置完成！")
    print("Token已配置: 9b09c4658d1b425b301dbb6286dbc44c1d613f6fb8000d1b93fe1bfa")
    print("=" * 50)
