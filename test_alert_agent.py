import redis
import json
import time
from datetime import datetime

# 连接Redis
r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

# 测试信号
test_signal = {
    "signal_id": f"test_{int(time.time())}",
    "symbol": "BTC/USDT",
    "side": "buy",
    "price": 70000.5,
    "confidence": 0.85,
    "timestamp": int(time.time()),
    "strategy": "MACD交叉策略"
}

# 推送到Redis
r.lpush('trading_signals', json.dumps(test_signal, ensure_ascii=False))
print(f"测试信号已推送到Redis: {json.dumps(test_signal, indent=2, ensure_ascii=False)}")

# 再推送一个卖出信号
test_signal2 = {
    "signal_id": f"test_{int(time.time()) + 1}",
    "symbol": "ETH/USDT",
    "side": "sell",
    "price": 3800.2,
    "confidence": 0.92,
    "timestamp": int(time.time()),
    "strategy": "RSI超卖策略"
}

time.sleep(0.1)
r.lpush('trading_signals', json.dumps(test_signal2, ensure_ascii=False))
print(f"第二个测试信号已推送到Redis: {json.dumps(test_signal2, indent=2, ensure_ascii=False)}")

print("\n请检查告警Agent是否收到并推送了这些信号")
