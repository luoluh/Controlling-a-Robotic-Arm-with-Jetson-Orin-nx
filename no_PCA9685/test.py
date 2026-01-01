import time
import Jetson.GPIO as GPIO

PIN_HIGH = 7   # 1-40 中的 7 号脚，输出高电平
PIN_LOW  = 15  # 1-40 中的 15 号脚，保持低电平

GPIO.setmode(GPIO.BOARD)  # 使用 1-40 脚序
GPIO.setup(PIN_HIGH, GPIO.OUT, initial=GPIO.HIGH)
GPIO.setup(PIN_LOW, GPIO.OUT,  initial=GPIO.LOW)

try:
    print("Pin 7 -> HIGH, Pin 15 -> LOW (保持)")
    while True:
        time.sleep(5)  # 持续输出，按 Ctrl+C 结束
finally:
    GPIO.cleanup()