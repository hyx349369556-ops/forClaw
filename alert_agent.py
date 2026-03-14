import redis
import json
import time
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/root/.openclaw/workspace/alert_agent.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class AlertAgent:
    def __init__(self, config_file: str = '/root/.openclaw/workspace/config_alert.json'):
        # 加载配置
        self.load_config(config_file)
        self.redis = None
        
        # 统计数据
        self.daily_stats = {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'total_signals': 0,
            'valid_signals': 0,
            'filtered_signals': 0,
            'pushed_signals': 0,
            'symbols': {}
        }
        
        # 已推送信号缓存
        self.pushed_signals = set()
        
    def load_config(self, config_file: str):
        """加载配置文件"""
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            # Redis配置
            redis_config = config.get('redis', {})
            self.redis_host = redis_config.get('host', 'localhost')
            self.redis_port = redis_config.get('port', 6379)
            self.redis_db = redis_config.get('db', 0)
            self.redis_key = redis_config.get('key', 'trading_signals')
            
            # 验证配置
            validation_config = config.get('validation', {})
            self.min_confidence = validation_config.get('min_confidence', 0.7)
            self.max_signal_age = validation_config.get('max_signal_age', 300)
            self.duplicate_window = validation_config.get('duplicate_window', 600)
            
            # 推送配置
            push_config = config.get('push', {})
            self.qq_webhook = push_config.get('qq_webhook', '')
            self.feishu_webhook = push_config.get('feishu_webhook', '')
            
            logger.info("配置文件加载成功")
        except Exception as e:
            logger.error(f"配置文件加载失败: {e}，使用默认配置")
            # 使用默认配置
            self.redis_host = 'localhost'
            self.redis_port = 6379
            self.redis_db = 0
            self.redis_key = 'trading_signals'
            self.min_confidence = 0.7
            self.max_signal_age = 300
            self.duplicate_window = 600
            self.qq_webhook = ''
            self.feishu_webhook = ''
    
    def connect_redis(self) -> bool:
        """连接Redis"""
        try:
            self.redis = redis.Redis(
                host=self.redis_host,
                port=self.redis_port,
                db=self.redis_db,
                decode_responses=True
            )
            self.redis.ping()
            logger.info("Redis连接成功")
            return True
        except Exception as e:
            logger.error(f"Redis连接失败: {e}")
            return False
    
    def validate_signal(self, signal: Dict) -> tuple[bool, str]:
        """验证信号有效性"""
        # 检查必填字段
        required_fields = ['symbol', 'side', 'price', 'confidence', 'timestamp', 'signal_id']
        for field in required_fields:
            if field not in signal:
                return False, f"缺少必填字段: {field}"
        
        # 检查信号年龄
        signal_time = datetime.fromtimestamp(signal['timestamp'])
        if (datetime.now() - signal_time).total_seconds() > self.max_signal_age:
            return False, "信号已过期"
        
        # 检查置信度
        if signal['confidence'] < self.min_confidence:
            return False, f"置信度过低: {signal['confidence']} < {self.min_confidence}"
        
        # 检查重复推送
        signal_key = f"{signal['signal_id']}_{signal['symbol']}_{signal['side']}"
        if signal_key in self.pushed_signals:
            return False, "信号已推送"
        
        # 检查价格合理性
        if signal['price'] <= 0:
            return False, f"价格无效: {signal['price']}"
        
        return True, "验证通过"
    
    def filter_duplicate_signals(self, signal: Dict) -> bool:
        """过滤重复信号"""
        signal_key = f"{signal['symbol']}_{signal['side']}_{int(signal['timestamp'] // self.duplicate_window)}"
        if signal_key in self.pushed_signals:
            return False
        self.pushed_signals.add(signal_key)
        
        # 清理过期的缓存
        cutoff = time.time() - self.duplicate_window * 2
        to_remove = [k for k in self.pushed_signals if isinstance(k, str) and int(k.split('_')[-1]) * self.duplicate_window < cutoff]
        for k in to_remove:
            self.pushed_signals.remove(k)
        
        return True
    
    def push_to_qq(self, signal: Dict) -> bool:
        """推送到QQ"""
        if not self.qq_webhook:
            logger.warning("QQ webhook未配置，跳过推送")
            return False
        
        try:
            message = self.format_signal_message(signal, platform='qq')
            response = requests.post(
                self.qq_webhook,
                json={'message': message},
                timeout=10
            )
            response.raise_for_status()
            logger.info(f"QQ推送成功: {signal['symbol']} {signal['side']}")
            return True
        except Exception as e:
            logger.error(f"QQ推送失败: {e}")
            return False
    
    def push_to_feishu(self, signal: Dict) -> bool:
        """推送到飞书"""
        if not self.feishu_webhook:
            logger.warning("飞书webhook未配置，跳过推送")
            return False
        
        try:
            message = self.format_signal_message(signal, platform='feishu')
            response = requests.post(
                self.feishu_webhook,
                json={
                    'msg_type': 'text',
                    'content': {'text': message}
                },
                timeout=10
            )
            response.raise_for_status()
            logger.info(f"飞书推送成功: {signal['symbol']} {signal['side']}")
            return True
        except Exception as e:
            logger.error(f"飞书推送失败: {e}")
            return False
    
    def format_signal_message(self, signal: Dict, platform: str = 'feishu') -> str:
        """格式化信号消息"""
        side_emoji = "🔴" if signal['side'].lower() == 'sell' else "🟢"
        timestamp = datetime.fromtimestamp(signal['timestamp']).strftime('%Y-%m-%d %H:%M:%S')
        
        if platform == 'qq':
            return f"""
{side_emoji} 交易信号提醒 {side_emoji}
币种: {signal['symbol']}
方向: {signal['side']}
价格: {signal['price']}
置信度: {signal['confidence']:.2%}
时间: {timestamp}
策略: {signal.get('strategy', '默认策略')}
            """.strip()
        else:  # feishu
            return f"""
{side_emoji} **交易信号提醒** {side_emoji}
> 币种: **{signal['symbol']}**
> 方向: **{signal['side']}**
> 价格: **{signal['price']}**
> 置信度: **{signal['confidence']:.2%}**
> 时间: {timestamp}
> 策略: {signal.get('strategy', '默认策略')}
            """.strip()
    
    def generate_daily_report(self) -> str:
        """生成每日统计报告"""
        date = self.daily_stats['date']
        total = self.daily_stats['total_signals']
        valid = self.daily_stats['valid_signals']
        filtered = self.daily_stats['filtered_signals']
        pushed = self.daily_stats['pushed_signals']
        
        # 币种统计
        symbol_stats = "\n".join([
            f"> {symbol}: {count}次" 
            for symbol, count in sorted(self.daily_stats['symbols'].items(), key=lambda x: x[1], reverse=True)
        ])
        
        report = f"""
📊 **{date} 交易信号统计报告** 📊
> 总接收信号: {total} 个
> 有效信号: {valid} 个 ({valid/total*100:.1f}%)
> 过滤信号: {filtered} 个 ({filtered/total*100:.1f}%)
> 成功推送: {pushed} 个 ({pushed/valid*100:.1f}%)

📈 **币种分布:**
{symbol_stats if symbol_stats else "> 无数据"}
        """.strip()
        
        return report
    
    def push_daily_report(self):
        """推送每日报告"""
        if self.daily_stats['total_signals'] == 0:
            logger.info("今日无信号数据，跳过报告推送")
            return
        
        report = self.generate_daily_report()
        logger.info(f"生成每日报告:\n{report}")
        
        # 推送到飞书
        if self.feishu_webhook:
            try:
                requests.post(
                    self.feishu_webhook,
                    json={
                        'msg_type': 'text',
                        'content': {'text': report}
                    },
                    timeout=10
                )
                logger.info("每日报告已推送到飞书")
            except Exception as e:
                logger.error(f"每日报告推送失败: {e}")
        
        # 推送到QQ
        if self.qq_webhook:
            try:
                requests.post(
                    self.qq_webhook,
                    json={'message': report.replace('**', '')},
                    timeout=10
                )
                logger.info("每日报告已推送到QQ")
            except Exception as e:
                logger.error(f"每日报告QQ推送失败: {e}")
    
    def reset_daily_stats(self):
        """重置每日统计"""
        self.push_daily_report()
        
        # 保存历史统计
        with open(f"/root/.openclaw/workspace/stats_{self.daily_stats['date']}.json", 'w') as f:
            json.dump(self.daily_stats, f, indent=2, ensure_ascii=False)
        
        # 重置统计数据
        self.daily_stats = {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'total_signals': 0,
            'valid_signals': 0,
            'filtered_signals': 0,
            'pushed_signals': 0,
            'symbols': {}
        }
        logger.info("每日统计已重置")
    
    def process_signal(self, signal_data: str) -> bool:
        """处理单个信号"""
        try:
            signal = json.loads(signal_data)
        except json.JSONDecodeError as e:
            logger.error(f"信号解析失败: {e}")
            self.daily_stats['filtered_signals'] += 1
            return False
        
        self.daily_stats['total_signals'] += 1
        
        # 验证信号
        is_valid, reason = self.validate_signal(signal)
        if not is_valid:
            logger.info(f"信号过滤: {reason}")
            self.daily_stats['filtered_signals'] += 1
            return False
        
        # 去重检查
        if not self.filter_duplicate_signals(signal):
            logger.info(f"重复信号过滤: {signal['symbol']} {signal['side']}")
            self.daily_stats['filtered_signals'] += 1
            return False
        
        self.daily_stats['valid_signals'] += 1
        
        # 更新币种统计
        symbol = signal['symbol']
        self.daily_stats['symbols'][symbol] = self.daily_stats['symbols'].get(symbol, 0) + 1
        
        # 推送信号
        qq_success = self.push_to_qq(signal)
        feishu_success = self.push_to_feishu(signal)
        
        if qq_success or feishu_success:
            self.daily_stats['pushed_signals'] += 1
            return True
        
        return False
    
    def run(self):
        """主运行循环"""
        logger.info("告警推送Agent启动")
        
        # 连接Redis
        if not self.connect_redis():
            logger.error("Redis连接失败，退出")
            return
        
        last_report_check = datetime.now()
        
        while True:
            try:
                # 检查是否需要生成每日报告（每天0点）
                now = datetime.now()
                if now.date() != last_report_check.date() and now.hour == 0:
                    self.reset_daily_stats()
                    last_report_check = now
                
                # 从Redis读取信号（阻塞读取）
                signal_data = self.redis.rpop(self.redis_key)
                if signal_data:
                    self.process_signal(signal_data)
                else:
                    # 没有信号时休眠1秒
                    time.sleep(1)
                
                # 定期检查Redis连接
                if int(time.time()) % 60 == 0:
                    try:
                        self.redis.ping()
                    except:
                        logger.warning("Redis连接断开，尝试重连")
                        if not self.connect_redis():
                            time.sleep(10)
                
            except KeyboardInterrupt:
                logger.info("收到中断信号，退出")
                self.push_daily_report()
                break
            except Exception as e:
                logger.error(f"主循环异常: {e}", exc_info=True)
                time.sleep(5)

if __name__ == "__main__":
    agent = AlertAgent()
    agent.run()
