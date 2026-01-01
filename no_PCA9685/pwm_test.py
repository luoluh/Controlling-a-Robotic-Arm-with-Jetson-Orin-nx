#!/usr/bin/env python
# -*- coding: utf-8 -*-

import RPi.GPIO as GPIO
import time

# 配置
SERVO1 = 32
SERVO2 = 33

# 初始化
GPIO.setmode(GPIO. BOARD)
GPIO.setup(SERVO1, GPIO.OUT)
GPIO.setup(SERVO2, GPIO.OUT)
pwm1 = GPIO.PWM(SERVO1, 50)
pwm2 = GPIO. PWM(SERVO2, 50)
pwm1.start(0)
pwm2.start(0)

def move(servo, angle):
    """移动舵机到指定角度"""
    duty = 2.5 + (angle / 180.0) * 10.0
    if servo == 1:
        pwm1.ChangeDutyCycle(duty)
    else:
        pwm2.ChangeDutyCycle(duty)
    time.sleep(0.5)
    print(f"舵机{servo} → {angle}°")

# 主循环
print("舵机测试 - 输入:  舵机号 角度 (例如: 1 90)")
print("输入 q 退出")

try:
    while True:
        cmd = input(">>> ").strip()
        if cmd == 'q':
            break
        
        parts = cmd.split()
        if len(parts) == 2:
            servo_id = int(parts[0])
            angle = float(parts[1])
            if servo_id in [1, 2] and 0 <= angle <= 180:
                move(servo_id, angle)
            else:
                print("错误: 舵机号 1或2, 角度 0-180")

finally:
    pwm1.stop()
    pwm2.stop()
    GPIO.cleanup()
    print("退出")