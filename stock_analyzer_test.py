import redis
import json
import time
from stock_analyzer import StockAnalyzer

def test_analyzer():
    """测试股票分析器功能"""
    analyzer = StockAnalyzer()
    
    # 测试Redis连接
    try:
        analyzer.redis_client.ping()
        print("✅ Redis连接成功")
    except Exception as e:
        print(f"❌ Redis连接失败: {e}")
        return
    
    # 写入测试数据
    test_stock_data = {
        'code': 'SH600000',
        'name': '浦发银行',
        'current_price': 8.5,
        'volume': 10000000,
        'avg_volume': 4000000,
        'high_20d': 8.2,
        'large_order_ratio': 0.6,
        'price_history': [7.8, 7.9, 8.0, 8.1, 8.2, 8.3, 8.4, 8.5] * 4,  # 32条数据
        'high_history': [7.9, 8.0, 8.1, 8.2, 8.3, 8.4, 8.5, 8.6] * 4,
        'low_history': [7.7, 7.8, 7.9, 8.0, 8.1, 8.2, 8.3, 8.4] * 4
    }
    
    try:
        analyzer.redis_client.hset(
            analyzer.stock_data_key,
            'SH600000',
            json.dumps(test_stock_data, ensure_ascii=False)
        )
        print("✅ 测试数据写入成功")
    except Exception as e:
        print(f"❌ 测试数据写入失败: {e}")
        return
    
    # 测试指标计算
    print("\n=== 指标计算测试 ===")
    prices = test_stock_data['price_history']
    high = test_stock_data['high_history']
    low = test_stock_data['low_history']
    
    dif, dea, macd = analyzer.calculate_macd(prices)
    print(f"MACD计算结果: DIF={dif}, DEA={dea}, MACD={macd}")
    
    rsi = analyzer.calculate_rsi(prices)
    print(f"RSI计算结果: {rsi}")
    
    k, d, j = analyzer.calculate_kdj(high, low, prices)
    print(f"KDJ计算结果: K={k}, D={d}, J={j}")
    
    # 测试信号识别
    print("\n=== 信号识别测试 ===")
    indicators = {
        'dif': dif, 'dea': dea, 'macd': macd,
        'rsi': rsi, 'k': k, 'd': d, 'j': j
    }
    signals = analyzer.detect_signals(test_stock_data, indicators)
    print(f"识别到 {len(signals)} 个信号:")
    for signal in signals:
        print(f"  - [{signal['type']}] {signal['name']}: {signal['description']} (置信度: {signal['confidence']}%)")
    
    # 测试运行一次主循环
    print("\n=== 主循环测试 ===")
    stock_data = analyzer.get_realtime_stock_data()
    print(f"读取到 {len(stock_data)} 只股票数据")
    
    # 清理测试数据
    analyzer.redis_client.hdel(analyzer.stock_data_key, 'SH600000')
    print("\n✅ 测试完成")

if __name__ == "__main__":
    test_analyzer()
