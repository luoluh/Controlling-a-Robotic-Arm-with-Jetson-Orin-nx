#cos.py

import math
from smbus2 import SMBus
import time
import collections
import queue
import threading
# PCA9685 默认地址
ADDR = 0x40
MODE1 = 0x00
PRESCALE = 0xFE
LED0_ON_L = 0x06

# 初始化 I2C
bus = SMBus(1)  # i2c-1

# 初始化 PCA9685
bus.write_byte_data(ADDR, MODE1, 0x00)
time.sleep(0.01)
bus.write_byte_data(ADDR, PRESCALE, 121)  # PWM频率 ~50Hz
bus.write_byte_data(ADDR, MODE1, 0xA1)
# 全局停止信号
stop = 0
time.sleep(0.01)
# ==================== 全局状态 ====================
current_off_states = {}  # 记录每个通道的当前位置
servo_filters = {}       # 每个通道的滤波器



class AdvancedFilter:
    """高级滤波器（消除微小抖动）"""
    def __init__(self):
        self.buffer = collections.deque(maxlen=5)  # 5点移动平均
        self.last_output = 0
        self.max_change = 15  # 最大单步变化量（可调整）
    
    def filter(self, value):
        """滤波处理"""
        self.buffer.append(value)
        avg = sum(self.buffer) / len(self.buffer)
        
        # 变化率限制（防止突变）
        if abs(avg - self.last_output) > self.max_change:
            if avg > self.last_output:
                filtered = self.last_output + self.max_change
            else:
                filtered = self.last_output - self.max_change
        else:
            filtered = avg
        
        self.last_output = filtered
        return int(filtered)
    
def set_pwm(channel, on, off):
    # 更新状态
    current_off_states[channel] = off
    """设置某一路PWM"""
    bus.write_byte_data(ADDR, LED0_ON_L + 4*channel, on & 0xFF)
    bus.write_byte_data(ADDR, LED0_ON_L + 4*channel + 1, on >> 8)
    bus.write_byte_data(ADDR, LED0_ON_L + 4*channel + 2, off & 0xFF)
    bus.write_byte_data(ADDR, LED0_ON_L + 4*channel + 3, off >> 8)
    

def set_pwm_smooth(channel, on, off):
    """平滑设置舵机位置（应用滤波）"""
    # 应用高级滤波
    filtered_off = servo_filters[channel].filter(off)
    
    # 设置硬件
    set_pwm(channel, on, filtered_off)

    # 缓入缓出函数
def ease_in_out(t):
    """增强版缓入缓出函数（三段式）"""
    if t < 0.3:  # 前30%时间：缓入
        return 3 * t * t * t
    elif t > 0.7:  # 后30%时间：缓出
        return 1 - 3 * (1 - t) * (1 - t) * (1 - t)
    else:  # 中间40%时间：匀速
        return t
def set_p(channel,on,off):
    """平滑移动舵机到目标位置"""
    # 获取当前位置
    current_off = current_off_states.get(channel, 600)
    # 计算总距离
    distance = off - current_off
     # 计算步长
    steps = 10  # 移动步长
    step_size = abs(int(distance / steps)) # 移动次数
    # 逐步移动
    for i in range(1, step_size):
         # 应用缓动函数
        eased_progress = ease_in_out(i/step_size)
        # 计算当前位置
        next_off = current_off + distance * eased_progress
        # 平滑设置位置
        set_pwm_smooth(channel, 0, int(next_off))
        #set_pwm(channel, on, int(next_off))
        #print(f"通道：{channel}的当前位置：{next_off}")
        time.sleep(0.1)
    # 确保到达目标
    set_pwm_smooth(channel, 0, off)
    

print("PCA9685 手动控制，输入 channel(0-15) 和 off(0-4095)，输入 exit 退出")
# 初始化所有通道
def init_servo_states():
    print("""初始化所有舵机通道状态""")
    global current_off_states, servo_filters
    # 初始化状态字典
    current_off_states = {}
    servo_filters = {}
    current_off_states[15] = 1200  # 默认0位置
    servo_filters[15] = AdvancedFilter()# 创建高级滤波器
    servo_filters[15].last_output = 1200
    set_p(15, 0, 1200)
    current_off_states[12] = 1300  # 默认0位置
    servo_filters[12] = AdvancedFilter()# 创建高级滤波器
    servo_filters[12].last_output = 1300
    set_p(12, 0, 1300)
    current_off_states[11] = 900  # 默认0位置
    servo_filters[11] = AdvancedFilter()# 创建高级滤波器
    servo_filters[11].last_output = 900
    set_p(11, 0, 900)
    current_off_states[8] = 1300  # 默认0位置
    servo_filters[8] = AdvancedFilter()# 创建高级滤波器
    servo_filters[8].last_output = 1300
    set_p(8, 0, 1300)

def angle1(x,a):
    """
    使用余弦定理计算三角形中边c所对的角C的度数。
    a, b, c 为三角形的三条边长。
    """
    
    b = 9.6
    c= 5.3
    #cos_C = (321.12-a*a)/307.2
    cos_C = (b*b+a*a-x*x-c*c)/(2*a*b)
    # 计算反余弦并转换为度数
    angle_C = math.degrees(math.acos(cos_C))
    return angle_C

def angle2(x,a):

    b = 9.6
    c= 5.3
    y=x*x+c*c
    cos_b1 = c/math.sqrt(y)
    cos_b2 = (b*b+y-a*a)/(2*math.sqrt(y)*b)
    angle_B1 = math.degrees(math.acos(cos_b1))
    angle_B2 = math.degrees(math.acos(cos_b2))
    angle_B = angle_B1+angle_B2
    return angle_B


def work(x):

    print(f"距离为 ： {x}")
    x=x+2
    old_a = -1
    sc = 0
    try:
        if(x >15):
            old_a = x
            sc = 1
        else:
            old_a = x
            sc = 0
        a = 15.3
        an1 = angle1(x, a)-15
        an2 = angle2(x, a)-90
        print(f"上面的角约为 {an1+10:.2f} 度。")
        print(f"右面的角约为 {an2+90:.2f} 度。")
                
            #===================
        #set_p(12, 0, 1300)
        if sc == 1:
                #
                #==============
            set_p(15, 0, 700)

            an1 = int(an1*9.5+500)
            print(f"上面的角约为 {an1}")
            if(an1>=500 and an1<=2300):
                set_p(11, 0, an1)
            else :
                print("an1出错")
            time.sleep(0.5)
                #
            an2 = int(an2*10+500)
            print(f"右面的角约为 {an2}")
            if(an2>=500 and an2<=2100):
                set_p(8, 0, an2)
            else :
                print("an2出错")
        
            time.sleep(0.5)
            set_p(15, 0, 960)
            #=======================

            print("缩短中")
            base = 10
            an1 = angle1(base, a)-15
            an2 = angle2(base, a)-90
            print(f"上面的角约为 {an1+10:.2f} 度。")
            print(f"右面的角约为 {an2+90:.2f} 度。")
            an2 = int(an2*10+500)
            print(f"右面的角约为 {an2}")
            if(an2>=500 and an2<=2100):
                set_p(8, 0, an2)
            else :
                print("an2出错")
            time.sleep(1)
            an1 = int(an1*9.5+500)
            print(f"上面的角约为 {an1}")
            if(an1>=500 and an1<=2300):
                set_p(11, 0, an1)
            else :
                print("an1出错")
            time.sleep(1)
            set_p(15, 0, 700)

        elif sc == 0:
            set_p(15, 0, 700)
            an1 = int(an1*9.5+500)
            print(f"上面的角约为 {an1}")
            if(an1>=500 and an1<=2300):
                set_p(11, 0, an1)
            else :
                print("an1出错")
            time.sleep(0.5)
                #
            an2 = int(an2*10+500)
            print(f"右面的角约为 {an2}")
            if(an2>=500 and an2<=2100):
                set_p(8, 0, an2)
            else :
                print("an2出错")
        
            time.sleep(0.5)
            set_p(15, 0, 960)
            #=======================

            print("伸长中")
            base = 22
            an1 = angle1(base, a)-15
            an2 = angle2(base, a)-90
            print(f"上面的角约为 {an1+10:.2f} 度。")
            print(f"右面的角约为 {an2+90:.2f} 度。")
            an2 = int(an2*10+500)
            print(f"右面的角约为 {an2}")
            if(an2>=500 and an2<=2100):
                set_p(8, 0, an2)
            else :
                print("an2出错")
            time.sleep(1)
            an1 = int(an1*9.5+500)
            print(f"上面的角约为 {an1}")
            if(an1>=500 and an1<=2300):
                set_p(11, 0, an1)
            else :
                print("an1出错")
            time.sleep(1)
            set_p(15, 0, 700)
    except Exception as e:
        print("输入错误:", e)
    return 1
        

# 定义斜率公式 (m 与 K 的关系)
def calculate_slope(K):
    """
    计算给定关键变量 K 对应的斜率 m
    公式: m = -4.260240E-05 * K + 2.638242E-02
    """
    return -4.260240e-05 * K + 2.638242e-02

# 定义截距公式 (b 与 K 的关系)
def calculate_intercept(K):
    """
    计算给定关键变量 K 对应的截距 b
    公式: b = 5.502720E-02 * K - 2.947802E+01
    """
    return 5.502720e-02 * K - 2.947802e+01
#计数橡素点的时间位置
def position(y):
    
    k = current_off_states.get(11)
    print(f"cos.py中k:  {k}    ================")
    m = calculate_slope(k)
    b = calculate_intercept(k)
    x = m*y+b
    x = x-0.5
    print(f"经过计算，盖子在 {x} cm 处")
    return x
#开机
# def attain(p):
#     print("寻找中")
#     while (p == 1):
#         set_p(11, 0, 700)
#         time.sleep(1)
#         set_p(11, 0, 1100)
#         time.sleep(1)

def attain():
    print("寻找中")
    set_p(15, 0, 1200)
    set_p(12, 0, 1300)
    set_p(11, 0, 900)
    set_p(8, 0, 1300)
    off = 700
    var = 10
    while not stop:  # 检查停止信号
        off = off+var
        if off == 1000:
            var = -10
            time.sleep(1)
        elif off == 700:
            var = 10
            time.sleep(1)
        set_p(11, 0, off)
           
    return off
               

def ppp():
    print("发送停止信号...=============================================================================================")
    global stop
    stop = 1  # 设置全局停止标志
def qqq():
    print("发送开始信号...=============================================================================================")
    global stop
    stop = 0  # 设置全局停止标志
def main():
    init_servo_states()
    while True:
        work(18.5)
# 测试代码（不会在被导入时执行）
if __name__ == "__main__":

    
    main()
    
    


