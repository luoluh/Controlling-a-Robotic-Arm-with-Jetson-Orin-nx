#!/usr/bin/env python
# -*- coding: utf-8 -*-

import RPi. GPIO as GPIO
import time

# 配置
SERVO1 = 15
SERVO2 = 33
SERVO3 = 32

# 初始化
GPIO.setmode(GPIO.BOARD)
GPIO.setup(SERVO1, GPIO. OUT)
GPIO.setup(SERVO2, GPIO.OUT)
GPIO.setup(SERVO3, GPIO.OUT)

pwm1 = GPIO.PWM(SERVO1, 50)
pwm2 = GPIO. PWM(SERVO2, 50)
pwm3 = GPIO.PWM(SERVO3, 50)

pwm1.start(0)
pwm2.start(0)
pwm3.start(0)

def move_servo(pwm, angle):
    """移动舵机到指定角度"""
    duty = 2.5 + (angle / 180.0) * 10.0
    pwm.ChangeDutyCycle(duty)
    time.sleep(0.5)
    pwm.ChangeDutyCycle(0)  # 停止发送信号，避免抖动

try:
    print("舵机控制启动")
    
    # # 舵机1：移动到90度
    # print("舵机1 → 90°")
    # move_servo(pwm1, 90)
    # time.sleep(5)  # 保持2秒
    
    # 舵机2：移动到45度
    print("舵机2 → 45°")
    move_servo(pwm2, 45)
    time.sleep(5)  # 保持2秒
    
    # # 舵机3：移动到135度
    # print("舵机3 → 135°")
    # move_servo(pwm3, 135)
    # time.sleep(5)  # 保持2秒
    
    # 全部归零
    print("全部归零")
    move_servo(pwm1, 0)
    move_servo(pwm2, 0)
    move_servo(pwm3, 0)
    time.sleep(5)  # 保持5秒
    print("完成")

finally:
    pwm1.stop()
    pwm2.stop()
    pwm3.stop()
    GPIO.cleanup()
    print("退出")