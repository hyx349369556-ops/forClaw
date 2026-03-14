import redis

r = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
print("尝试连接Redis...")
print("连接结果:", r.ping())
print("Redis连接成功")
