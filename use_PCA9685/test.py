#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from adafruit_servokit import ServoKit
import time
import threading

kit = ServoKit(channels=16, address=0x40)

class RoboticArm:
    """四自由度机械臂控制器"""
    
    def __init__(self):
        # 定义四个舵机：底座、肩、肘、腕
        self.servos = {
            'base': 0,      # 底座旋转
            'shoulder': 1,  # 肩关节
            'elbow': 2,     # 肘关节
            'wrist': 3      # 腕关节/夹爪
        }
        # 当前角度
        self.current_angles = {
            'base': 90,
            'shoulder': 90,
            'elbow': 90,
            'wrist':  90
        }
        # 初始化位置
        self.reset()
    
    def reset(self):
        """复位到初始位置"""
        print("机械臂复位...")
        for name, channel in self.servos.items():
            kit.servo[channel]. angle = 90
            self.current_angles[name] = 90
        time.sleep(1)
    
    def move_to_position(self, target_angles, duration=2.0):
        """
        平滑移动到目标位置（所有舵机协调运动）
        target_angles: 字典 {'base': 角度, 'shoulder': 角度, ... }
        duration: 运动时间（秒）
        """
        steps = 50  # 分50步完成
        delay = duration / steps
        
        # 计算每个舵机的步进值
        step_sizes = {}
        for name in self.servos. keys():
            if name in target_angles:
                current = self.current_angles[name]
                target = target_angles[name]
                step_sizes[name] = (target - current) / steps
            else:
                step_sizes[name] = 0
        
        # 同步移动
        for step in range(steps):
            for name, channel in self.servos.items():
                if step_sizes[name] != 0:
                    new_angle = self.current_angles[name] + step_sizes[name]
                    kit.servo[channel].angle = int(new_angle)
            time.sleep(delay)
        
        # 更新当前角度
        for name, angle in target_angles.items():
            self.current_angles[name] = angle
            print(f"{name}:  {angle}°")
    
    def move_sequence(self, positions, duration_per_move=2.0):
        """执行一系列动作序列"""
        for i, pos in enumerate(positions):
            print(f"\n动作 {i+1}:")
            self.move_to_position(pos, duration_per_move)
            time.sleep(0.5)

# ============ 使用示例 ============

if __name__ == "__main__":
    arm = RoboticArm()
    
    # 定义一组动作序列
    positions = [
        # 动作1: 伸展
        {'base': 90, 'shoulder': 45, 'elbow': 135, 'wrist': 90},
        
        # 动作2: 抓取准备
        {'base': 60, 'shoulder': 60, 'elbow': 120, 'wrist': 45},
        
        # 动作3: 抓取
        {'base': 60, 'shoulder': 75, 'elbow': 105, 'wrist': 90},
        
        # 动作4: 提升
        {'base': 60, 'shoulder': 45, 'elbow': 90, 'wrist': 90},
        
        # 动作5: 旋转放置
        {'base': 120, 'shoulder': 60, 'elbow': 120, 'wrist': 90},
        
        # 动作6: 释放
        {'base': 120, 'shoulder': 75, 'elbow': 105, 'wrist': 45},
    ]
    
    print("开始执行机械臂动作序列...")
    arm.move_sequence(positions, duration_per_move=2.0)
    
    # 复位
    arm.reset()
    print("\n完成！")