import socket
import time
import os

services = [
    (os.getenv("DB_HOST", "db"), int(os.getenv("DB_PORT", 5432))),
    (os.getenv("REDIS_HOST", "redis"), int(os.getenv("REDIS_PORT", 6379))),
]


def wait_for(host, port, timeout=1.0):
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        s.close()
        return True
    except Exception:
        return False


print("Waiting for dependent services...")
for host, port in services:
    while True:
        if wait_for(host, port):
            print(f"{host}:{port} is available")
            break
        print(f"Waiting for {host}:{port}...")
        time.sleep(1)
print("All services are available, starting app")
