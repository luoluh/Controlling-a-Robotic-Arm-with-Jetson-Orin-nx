#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from adafruit_servokit import ServoKit
import time

kit = ServoKit(channels=16, address=0x40)

class GripperArm:
    """带夹爪的机械臂控制器"""
    
    def __init__(self):
        # 定义四个舵机的通道和功能
        self.servos = {
            'base': 0,      # 底座旋转 (0-180度)
            'shoulder': 1,  # 肩关节 (0度=向下, 180度=向上)
            'elbow': 2,     # 肘关节 (0度=折叠, 180度=伸直)
            'gripper': 3    # 夹爪 (0度=张开, 180度=夹紧)
        }
        
        # 当前角度
        self.current_angles = {
            'base': 90,
            'shoulder': 90,
            'elbow': 90,
            'gripper':  0  # 初始张开
        }
        
        print("机械臂初始化...")
        self.init_position()
    
    def init_position(self):
        """初始化位置"""
        init_pos = {
            'base': 90,
            'shoulder': 120,  # 稍微抬起
            'elbow':  60,      # 稍微折叠
            'gripper':  0      # 张开
        }
        self.move_to_position(init_pos, duration=2.0)
        print("初始化完成！")
    
    def move_to_position(self, target_angles, duration=1.5):
        """
        平滑移动到目标位置
        target_angles: 字典 {'base': 角度, 'shoulder': 角度, ... }
        duration: 运动时间（秒）
        """
        steps = 50
        delay = duration / steps
        
        # 计算步进值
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
                    new_angle = self.current_angles[name] + step_sizes[name] * (step + 1)
                    kit.servo[channel].angle = int(max(0, min(180, new_angle)))
            time.sleep(delay)
        
        # 更新当前角度
        for name, angle in target_angles.items():
            self.current_angles[name] = angle
        
        # 显示当前状态
        status = " | ".join([f"{name}:  {self.current_angles[name]:.0f}°" 
                            for name in self.servos. keys()])
        print(f"  [{status}]")
    
    def open_gripper(self):
        """张开夹爪"""
        print("张开夹爪...")
        self.move_to_position({'gripper':  0}, duration=0.5)
    
    def close_gripper(self):
        """夹紧夹爪"""
        print("夹紧夹爪...")
        self.move_to_position({'gripper':  180}, duration=0.5)
    
    def pick_and_place(self, pick_pos, place_pos):
        """
        执行完整的夹取和放置动作
        pick_pos: 抓取位置 {'base': x, 'shoulder': y, 'elbow': z}
        place_pos: 放置位置 {'base': x, 'shoulder': y, 'elbow': z}
        """
        print("\n=== 开始夹取流程 ===\n")
        
        # 1. 张开夹爪
        self.open_gripper()
        time.sleep(0.5)
        
        # 2. 移动到抓取位置上方（安全高度）
        print("移动到抓取位置上方...")
        safe_pick = pick_pos.copy()
        safe_pick['shoulder'] = pick_pos['shoulder'] - 20  # 抬高20度
        self.move_to_position(safe_pick, duration=2.0)
        time.sleep(0.5)
        
        # 3. 下降到抓取位置
        print("下降到抓取位置...")
        self.move_to_position(pick_pos, duration=1.5)
        time.sleep(0.5)
        
        # 4. 夹紧物体
        self.close_gripper()
        time.sleep(0.8)
        
        # 5. 提升物体
        print("提升物体...")
        self.move_to_position(safe_pick, duration=1.5)
        time.sleep(0.5)
        
        # 6. 移动到放置位置上方
        print("移动到放置位置上方...")
        safe_place = place_pos.copy()
        safe_place['shoulder'] = place_pos['shoulder'] - 20
        self.move_to_position(safe_place, duration=2.5)
        time.sleep(0.5)
        
        # 7. 下降到放置位置
        print("下降到放置位置...")
        self.move_to_position(place_pos, duration=1.5)
        time.sleep(0.5)
        
        # 8. 松开物体
        self.open_gripper()
        time.sleep(0.8)
        
        # 9. 抬起
        print("抬起机械臂...")
        self.move_to_position(safe_place, duration=1.5)
        time.sleep(0.5)
        
        # 10. 返回初始位置
        print("返回初始位置...")
        self.init_position()
        
        print("\n=== 夹取流程完成！ ===\n")

# ============ 使用示例 ============

if __name__ == "__main__":
    # 创建机械臂对象
    arm = GripperArm()
    time.sleep(1)
    
    # 定义抓取位置（左前方低处）
    pick_position = {
        'base': 60,       # 底座向左转30度
        'shoulder': 130,  # 肩向下
        'elbow': 90       # 肘伸展
    }
    
    # 定义放置位置（右前方）
    place_position = {
        'base': 120,      # 底座向右转30度
        'shoulder':  110,  # 稍微高一点
        'elbow': 100      # 稍微伸展
    }
    
    # 执行夹取动作
    try:
        arm.pick_and_place(pick_position, place_position)
        print(" 任务完成！")
        
    except KeyboardInterrupt:
        print("\n 程序被中断")
        arm.init_position()
    except Exception as e:
        print(f" 出错了: {e}")
        arm.init_position()