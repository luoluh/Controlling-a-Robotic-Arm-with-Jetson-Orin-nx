#!/usr/bin/env python3
# a1.py - 完整的YOLOv5推理和屏幕显示方案

import gi
gi.require_version('Gst', '1.0')
gi.require_version('GstApp', '1.0')

import torch
import sys
import cv2
import numpy as np
import os
import signal
import threading
import queue
import time
import subprocess
from gi.repository import Gst, GstApp, GLib
# ==============================pwm配置==================
import cos


Gst.init(sys.argv)

# ==================== 配置区域 ====================
weight_path = '/home/gg1/test_1/module/best.pt'
yolov5_repo = '/home/gg1/test_1/yolov5-6.0'
device = 'cuda:0' if torch.cuda.is_available() else 'cpu'
print(f"使用设备: {device}")

# 显示配置
DISPLAY_WIDTH = 1280
DISPLAY_HEIGHT = 720
DISPLAY_FPS = 30

# 性能配置
QUEUE_MAXSIZE = 4  # 减小队列大小降低延迟
CONFIDENCE_THRESHOLD = 0.3  # 置信度阈值
# ==================================================

print("🔄 加载YOLOv5模型...")
try:
    sys.path.insert(0, yolov5_repo)
    model = torch.hub.load(yolov5_repo, 'custom', path=weight_path, source='local', device=device)
    model.conf = CONFIDENCE_THRESHOLD  # 设置置信度阈值
    print(f"✅ 模型加载成功")
    
    # 预热模型
    print("🔥 预热模型...")
    dummy_input = torch.zeros(1, 3, 640, 640).to(device)
    model(dummy_input)
    print("🔥 模型预热完成")
except Exception as e:
    print("❌ 模型加载失败:", e)
    sys.exit(1)

# 全局变量
stop_event = threading.Event()
frame_queue = queue.Queue(maxsize=QUEUE_MAXSIZE)
#机械臂
armp = queue.Queue(maxsize=1)

loop = None
early_on = 1
k = 0 #获取当前的k值，用于计算，定位
# ==============================pwm配置==================
# 修改 i2c_pwm 函数

def i2c_pwm():
    global early_on
    cos.init_servo_states()
    shibie = 0
    while not stop_event.is_set() and shibie == 0:
        
        cos.attain()
        print("🔄 机械臂控制线程启动")
        try:
            # 延长超时时间
            det1,k= armp.get(timeout=1.0)
            print("✅ 从队列获取数据")
            # 检查数据类型
            if isinstance(det1, (list, tuple, np.ndarray)) and len(det1) >= 6:
                x1, y1, x2, y2, conf, cls_id = det1[:6]
                print(f"x1: {x1}, y1: {y1}, x2: {x2}, y2: {y2}")
                y = (y1+y2)/2
                cos.set_p(11, 0, k)
                print(f"检测到后恢复的k : {k}")
                distance = cos.position(y)
                early_on = cos.work(distance)
                cos.qqq()
                time.sleep(1)
            else:
                print(f"⚠️ 无效数据类型: {type(det1)}, 内容: {det1}")
        except Exception as e:
            pass
            # print(f"⚠️ 机械臂控制错误: {e}")
            # time.sleep(0.5)
    
    print("🛑 机械臂控制线程退出")

# ===================================================
# ==================== GStreamer显示管道 ====================
class GStreamerDisplay:
    def __init__(self):
        self.pipeline = None
        self.appsrc = None
        self.setup_display_pipeline()
        
    def setup_display_pipeline(self):
        """设置GStreamer显示管道"""
        pipeline_str = (
            f"appsrc name=source format=time is-live=true do-timestamp=true "
            f"caps=video/x-raw,format=BGR,width={DISPLAY_WIDTH},height={DISPLAY_HEIGHT},framerate={DISPLAY_FPS}/1 ! "
            "videoconvert ! video/x-raw,format=RGBA ! "
            "nvvidconv ! nvoverlaysink sync=false async=false name=overlay"
        )
        
        try:
            self.pipeline = Gst.parse_launch(pipeline_str)
            self.appsrc = self.pipeline.get_by_name("source")
            
            # 配置appsrc
            self.appsrc.set_property("format", Gst.Format.TIME)
            self.appsrc.set_property("block", True)
            self.appsrc.set_property("max-bytes", 0)
            
            # 启动管道
            ret = self.pipeline.set_state(Gst.State.PLAYING)
            if ret == Gst.StateChangeReturn.FAILURE:
                print("❌ 显示管道启动失败")
                return False
                
            print("✅ GStreamer显示管道创建成功")
            return True
            
        except Exception as e:
            print(f"❌ 显示管道创建失败: {e}")
            return False
    
    def push_frame(self, frame):
        """推送帧到显示管道"""
        if not self.appsrc or stop_event.is_set():
            return False
            
        try:
            # 调整图像尺寸
            if frame.shape[:2] != (DISPLAY_HEIGHT, DISPLAY_WIDTH):
                frame = cv2.resize(frame, (DISPLAY_WIDTH, DISPLAY_HEIGHT))
            
            # 转换为GStreamer缓冲区
            height, width, channels = frame.shape
            data = frame.tobytes()
            
            buffer = Gst.Buffer.new_allocate(None, len(data), None)
            buffer.fill(0, data)
            
            # 推送缓冲区
            ret = self.appsrc.emit("push-buffer", buffer)
            return ret == Gst.FlowReturn.OK
            
        except Exception as e:
            print(f"⚠️ 显示推送失败: {e}")
            return False
    
    def cleanup(self):
        """清理资源"""
        if self.pipeline:
            self.pipeline.set_state(Gst.State.NULL)
    
# 创建显示实例
display = GStreamerDisplay()

# ==================== 推理工作线程 ====================
def inference_worker():
    """推理工作线程"""
    print("🔄 启动推理工作线程...")
    global early_on
    while not stop_event.is_set() or not frame_queue.empty():
        try:
            # 从队列获取帧数据
            data_bytes, width, height, timestamp,k = frame_queue.get(timeout=0.1)
        except queue.Empty:
            if stop_event.is_set():
                break
            continue
            
        try:
            # 转换YUV NV12到BGR
            yuv_array = np.frombuffer(data_bytes, dtype=np.uint8)
            img = cv2.cvtColor(yuv_array.reshape((height * 3 // 2, width)), 
                              cv2.COLOR_YUV2BGR_NV12)
            if early_on == 1:
                # YOLOv5推理
                results = model(img)
                
                #print(f"开始阶段值： early_on = {early_on}")
                # 获取渲染后的图像
                rendered = results.render()
                if rendered:
                    #print(f"k = {cos.current_off_states.get(11)}")#获取当前的k值，用于计算，定位
                    annotated = rendered[0] if isinstance(rendered, list) else np.squeeze(rendered)
                    
                    # 显示到屏幕
                    success = display.push_frame(annotated)
                    if not success:
                        print("⚠️ 显示推送失败")
                        
                    # 打印检测信息（可选）
                    detections = results.xyxy[0]

                    if len(detections) > 0:
                    #----------------------------------------------------------
                        det1 = detections[0]
                    # 转换为可序列化格式
                        if isinstance(det1, torch.Tensor):
                            det1_np = det1.cpu().numpy()
                        else:
                            det1_np = np.array(det1)
                        #判断x,y是否可以抓取
                        x1, y1, x2, y2, conf, cls_id = det1[:6]
                        if((y1+y2)/2>160 and (y1+y2)/2<460):
                            print(f"现在应该这个是最早的 k ：{k}-----")
                            early_on = 0
                            cos.ppp()
                            try:
                                if armp.full():
                                    old_data = armp.get_nowait()
                                armp.put((det1_np,k), timeout=0.5)
                                print("✅ 机械臂数据输入成功")
                            except Exception as e:
                                print(f"⚠️ 放入队列失败: {e}")
                            #-----------------------------------------------------------------------
                        print(f"📹 检测到 {len(detections)} 个目标")
            else:
                # 如果没有检测到目标，显示原始图像
                #display.push_frame(img)
                pass
                
        except Exception as e:
            print(f"⚠️ 推理失败: {e}")
        finally:
            frame_queue.task_done()
            
    print("🛑 推理工作线程退出")

# ==================== GStreamer摄像头回调 ====================
frame_counter = 0

def on_new_sample(appsink):
    """从GStreamer管道获取新帧"""
    global frame_counter
    #global k #获取当前的k值，用于计算，定位
    if stop_event.is_set():
        return Gst.FlowReturn.EOS

    sample = appsink.pull_sample()
    if not sample:
        return Gst.FlowReturn.ERROR

    buffer = sample.get_buffer()
    caps = sample.get_caps()
    s = caps.get_structure(0)
    width = s.get_value('width')
    height = s.get_value('height')

    success, map_info = buffer.map(Gst.MapFlags.READ)
    if not success:
        return Gst.FlowReturn.ERROR

    try:
        frame_counter += 1
        data_bytes = bytes(map_info.data)
        
        # 将帧数据放入队列
        if not frame_queue.full():
            k = cos.current_off_states.get(11)#获取当前的k值，用于计算，定位
            frame_queue.put((data_bytes, width, height, frame_counter,k), timeout=0.1)
        else:
            # 队列满时丢弃最旧的帧
            try:
                frame_queue.get_nowait()  # 丢弃一帧
                k = cos.current_off_states.get(11)#获取当前的k值，用于计算，定位
                frame_queue.put((data_bytes, width, height, frame_counter,k), timeout=0.1)
            except queue.Empty:
                pass
                
    except Exception as e:
        print(f"⚠️ 帧处理错误: {e}")
    finally:
        buffer.unmap(map_info)

    return Gst.FlowReturn.OK

# ==================== 信号处理 ====================
def handle_sigint(sig, frame):
    print("\n🛑 捕获到中断信号，准备退出...")
    stop_event.set()
    if loop and loop.is_running():
        loop.quit()

signal.signal(signal.SIGINT, handle_sigint)

# ==================== 主GStreamer管道 ====================
def create_camera_pipeline():
    """创建摄像头采集管道"""
    pipeline_str = (
        "nvarguscamerasrc sensor-mode=4 ! "
        "video/x-raw(memory:NVMM), format=NV12, width=1280, height=720, framerate=30/1 ! "
        "queue max-size-buffers=3 leaky=downstream ! "
        "nvvidconv ! video/x-raw, format=NV12 ! "
        "appsink name=mysink emit-signals=true max-buffers=3 drop=true sync=false"
    )
    
    print(f"🚀 启动摄像头管道: {pipeline_str}")
    return pipeline_str

# ==================== 主函数 ====================
def main():
    global loop
    
    # 创建摄像头管道
    pipeline_str = create_camera_pipeline()
    
    try:
        pipeline = Gst.parse_launch(pipeline_str)
        appsink = pipeline.get_by_name("mysink")
        appsink.connect("new-sample", on_new_sample)
    except Exception as e:
        print(f"❌ 管道创建失败: {e}")
        return

    # 总线消息处理
    def on_bus_message(bus, message):
        mtype = message.type
        if mtype == Gst.MessageType.EOS:
            print("🔚 流结束")
            stop_event.set()
            if loop and loop.is_running():
                loop.quit()
        elif mtype == Gst.MessageType.ERROR:
            err, debug = message.parse_error()
            print(f"❌ GStreamer错误: {err}, {debug}")
            stop_event.set()
            if loop and loop.is_running():
                loop.quit()
        elif mtype == Gst.MessageType.WARNING:
            warn, debug = message.parse_warning()
            print(f"⚠️ GStreamer警告: {warn}")
        return True

    bus = pipeline.get_bus()
    bus.add_signal_watch()
    bus.connect("message", on_bus_message)

    # 启动摄像头管道
    print("🔄 启动摄像头管道...")
    ret = pipeline.set_state(Gst.State.PLAYING)
    if ret == Gst.StateChangeReturn.FAILURE:
        print("❌ 摄像头管道启动失败")
        return

    # 启动推理线程
    inference_thread = threading.Thread(target=inference_worker)
    inference_thread.daemon = True
    inference_thread.start()

    #启动机械臂线程===========================
    i2cpwm = threading.Thread(target=i2c_pwm)
    i2cpwm.daemon = True
    i2cpwm.start()
    
    print("🎬 开始实时目标检测...")
    print("📺 推理结果将显示在HDMI屏幕上")
    print("⏹️  按 Ctrl+C 停止程序")
    print(f"机械臂线程状态: {'运行中' if i2cpwm.is_alive() else '未启动'}")
    # 主循环
    loop = GLib.MainLoop()
    try:
        loop.run()
    except KeyboardInterrupt:
        print("\n🛑 用户中断程序")
    except Exception as e:
        print(f"主循环异常: {e}")
    finally:
        # 清理资源
        print("🧹 清理资源...")
        stop_event.set()
        
        pipeline.set_state(Gst.State.NULL)
        display.cleanup()
        
        inference_thread.join(timeout=5.0)
        
        print("✅ 程序退出完成")

if __name__ == "__main__":
    main()