#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from adafruit_servokit import ServoKit
import time

kit = ServoKit(channels=16, address=0x40)

print("测试夹爪方向...")

# 假设夹爪在通道3
gripper_channel = 3

print("\n测试1: 角度 0 度")
kit.servo[gripper_channel].angle = 0
time.sleep(2)
input("观察夹爪状态，按回车继续...")

print("\n测试2: 角度 90 度")
kit.servo[gripper_channel].angle = 90
time. sleep(2)
input("观察夹爪状态，按回车继续...")

print("\n测试3: 角度 180 度")
kit.servo[gripper_channel]. angle = 180
time.sleep(2)
input("观察夹爪状态，按回车继续...")

print("\n请记录：")
print("0度时夹爪是:  ______ (张开/夹紧)")
print("180度时夹爪是:  ______ (张开/夹紧)")