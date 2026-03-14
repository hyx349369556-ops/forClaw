import redis
import json
import time
import pandas as pd
import numpy as np
from datetime import datetime

class StockAnalyzer:
    def __init__(self):
        # Redis连接配置
        self.redis_client = redis.Redis(
            host='localhost',
            port=6379,
            db=0,
            decode_responses=True
        )
        self.stock_data_key = 'stock:realtime:data'
        self.analysis_result_key = 'stock:analysis:results'
        self.signal_key = 'stock:signals'
        
        # 指标参数配置
        self.macd_fast = 12
        self.macd_slow = 26
        self.macd_signal = 9
        self.rsi_period = 14
        self.kdj_n = 9
        self.kdj_m1 = 3
        self.kdj_m2 = 3
        
        # 信号阈值
        self.volume_threshold = 2.0  # 放量倍数
        self.breakthrough_threshold = 0.03  # 突破涨幅阈值

    def get_realtime_stock_data(self):
        """从Redis读取实时行情数据"""
        try:
            data = self.redis_client.hgetall(self.stock_data_key)
            if not data:
                return {}
            # 解析每个股票的数据
            stock_data = {}
            for code, json_data in data.items():
                try:
                    stock_data[code] = json.loads(json_data)
                except json.JSONDecodeError:
                    print(f"解析股票{code}数据失败")
                    continue
            return stock_data
        except Exception as e:
            print(f"读取Redis数据失败: {e}")
            return {}

    def calculate_macd(self, prices):
        """计算MACD指标"""
        if len(prices) < self.macd_slow:
            return None, None, None
        
        ema_fast = pd.Series(prices).ewm(span=self.macd_fast, adjust=False).mean()
        ema_slow = pd.Series(prices).ewm(span=self.macd_slow, adjust=False).mean()
        dif = ema_fast - ema_slow
        dea = dif.ewm(span=self.macd_signal, adjust=False).mean()
        macd = (dif - dea) * 2
        
        return round(dif.iloc[-1], 4), round(dea.iloc[-1], 4), round(macd.iloc[-1], 4)

    def calculate_rsi(self, prices):
        """计算RSI指标"""
        if len(prices) < self.rsi_period + 1:
            return None
        
        deltas = np.diff(prices)
        gains = deltas[deltas > 0]
        losses = -deltas[deltas < 0]
        
        avg_gain = np.mean(gains[-self.rsi_period:]) if len(gains) >= self.rsi_period else np.mean(gains) if gains.size > 0 else 0
        avg_loss = np.mean(losses[-self.rsi_period:]) if len(losses) >= self.rsi_period else np.mean(losses) if losses.size > 0 else 0
        
        if avg_loss == 0:
            return 100.0
        if avg_gain == 0:
            return 0.0
        
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        
        return round(rsi, 2)

    def calculate_kdj(self, high, low, close):
        """计算KDJ指标"""
        if len(high) < self.kdj_n:
            return None, None, None
        
        df = pd.DataFrame({'high': high, 'low': low, 'close': close})
        low_min = df['low'].rolling(window=self.kdj_n).min()
        high_max = df['high'].rolling(window=self.kdj_n).max()
        
        rsv = ((df['close'] - low_min) / (high_max - low_min)) * 100
        k = rsv.ewm(span=self.kdj_m1, adjust=False).mean()
        d = k.ewm(span=self.kdj_m2, adjust=False).mean()
        j = 3 * k - 2 * d
        
        return round(k.iloc[-1], 2), round(d.iloc[-1], 2), round(j.iloc[-1], 2)

    def detect_signals(self, stock_data, indicators):
        """识别买卖信号"""
        signals = []
        code = stock_data['code']
        current_price = stock_data['current_price']
        volume = stock_data['volume']
        avg_volume = stock_data.get('avg_volume', volume)
        high_20d = stock_data.get('high_20d', current_price * 1.1)
        
        # 1. 放量突破信号
        volume_ratio = volume / avg_volume if avg_volume > 0 else 0
        breakthrough_ratio = (current_price - high_20d) / high_20d if high_20d > 0 else 0
        
        if volume_ratio >= self.volume_threshold and breakthrough_ratio >= self.breakthrough_threshold:
            signals.append({
                'type': 'buy',
                'name': '放量突破',
                'confidence': min(volume_ratio * 20 + breakthrough_ratio * 100, 100),
                'description': f"成交量放大{volume_ratio:.1f}倍，突破20日高点，涨幅{breakthrough_ratio*100:.2f}%"
            })
        
        # 2. MACD金叉信号
        if indicators.get('macd') and indicators.get('dif') and indicators.get('dea'):
            if indicators['dif'] > indicators['dea'] and indicators['macd'] > 0:
                signals.append({
                    'type': 'buy',
                    'name': 'MACD金叉',
                    'confidence': 70,
                    'description': f"MACD金叉，DIF={indicators['dif']}, DEA={indicators['dea']}"
                })
            elif indicators['dif'] < indicators['dea'] and indicators['macd'] < 0:
                signals.append({
                    'type': 'sell',
                    'name': 'MACD死叉',
                    'confidence': 70,
                    'description': f"MACD死叉，DIF={indicators['dif']}, DEA={indicators['dea']}"
                })
        
        # 3. RSI超买超卖信号
        if indicators.get('rsi'):
            rsi = indicators['rsi']
            if rsi > 80:
                signals.append({
                    'type': 'sell',
                    'name': 'RSI超买',
                    'confidence': 75,
                    'description': f"RSI={rsi}，进入超买区间，有回调风险"
                })
            elif rsi < 20:
                signals.append({
                    'type': 'buy',
                    'name': 'RSI超卖',
                    'confidence': 75,
                    'description': f"RSI={rsi}，进入超卖区间，有反弹需求"
                })
        
        # 4. KDJ信号
        if indicators.get('k') and indicators.get('d') and indicators.get('j'):
            k, d, j = indicators['k'], indicators['d'], indicators['j']
            if k < 20 and d < 20 and j < 0 and k > d:
                signals.append({
                    'type': 'buy',
                    'name': 'KDJ低位金叉',
                    'confidence': 80,
                    'description': f"KDJ低位金叉，K={k}, D={d}, J={j}"
                })
            elif k > 80 and d > 80 and j > 100 and k < d:
                signals.append({
                    'type': 'sell',
                    'name': 'KDJ高位死叉',
                    'confidence': 80,
                    'description': f"KDJ高位死叉，K={k}, D={d}, J={j}"
                })
        
        # 5. 机构入场信号（大额成交量占比）
        if 'large_order_ratio' in stock_data and stock_data['large_order_ratio'] > 0.5:
            signals.append({
                'type': 'buy',
                'name': '机构入场',
                'confidence': 85,
                'description': f"大单成交占比{stock_data['large_order_ratio']*100:.1f}%，机构资金流入明显"
            })
        
        return signals

    def save_analysis_result(self, code, result):
        """保存分析结果到Redis"""
        try:
            self.redis_client.hset(
                self.analysis_result_key,
                code,
                json.dumps(result, ensure_ascii=False)
            )
            # 设置过期时间，保留最近1小时数据
            self.redis_client.expire(self.analysis_result_key, 3600)
        except Exception as e:
            print(f"保存分析结果失败: {e}")

    def save_signal(self, code, signal):
        """保存交易信号到Redis并触发告警"""
        try:
            signal_data = {
                'code': code,
                'timestamp': int(time.time()),
                'datetime': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                **signal
            }
            # 保存到信号列表
            self.redis_client.lpush(self.signal_key, json.dumps(signal_data, ensure_ascii=False))
            # 只保留最近1000条信号
            self.redis_client.ltrim(self.signal_key, 0, 999)
            
            # 触发告警（这里可以扩展为发送到消息队列或通知系统）
            print(f"[信号触发] {code} - {signal['name']} - {signal['description']}")
            
        except Exception as e:
            print(f"保存信号失败: {e}")

    def run(self):
        """主运行循环"""
        print("股票信号分析Agent启动，开始持续处理数据...")
        while True:
            try:
                # 读取实时行情数据
                stock_data = self.get_realtime_stock_data()
                if not stock_data:
                    print("无实时行情数据，等待1秒...")
                    time.sleep(1)
                    continue
                
                # 逐个分析股票
                for code, data in stock_data.items():
                    # 确保有足够的历史数据
                    if 'price_history' not in data or len(data['price_history']) < 30:
                        continue
                    
                    prices = data['price_history']
                    high = data.get('high_history', prices)
                    low = data.get('low_history', prices)
                    
                    # 计算技术指标
                    indicators = {}
                    dif, dea, macd = self.calculate_macd(prices)
                    if dif is not None:
                        indicators['dif'] = dif
                        indicators['dea'] = dea
                        indicators['macd'] = macd
                    
                    rsi = self.calculate_rsi(prices)
                    if rsi is not None:
                        indicators['rsi'] = rsi
                    
                    k, d, j = self.calculate_kdj(high, low, prices)
                    if k is not None:
                        indicators['k'] = k
                        indicators['d'] = d
                        indicators['j'] = j
                    
                    # 识别信号
                    signals = self.detect_signals(data, indicators)
                    
                    # 保存分析结果
                    analysis_result = {
                        'code': code,
                        'name': data.get('name', ''),
                        'current_price': data['current_price'],
                        'timestamp': int(time.time()),
                        'datetime': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                        'indicators': indicators,
                        'signals': signals
                    }
                    self.save_analysis_result(code, analysis_result)
                    
                    # 保存信号并触发告警
                    for signal in signals:
                        self.save_signal(code, signal)
                
                # 每秒处理一次
                time.sleep(1)
                
            except KeyboardInterrupt:
                print("收到停止信号，正在退出...")
                break
            except Exception as e:
                print(f"运行时错误: {e}")
                time.sleep(5)

if __name__ == "__main__":
    analyzer = StockAnalyzer()
    analyzer.run()
