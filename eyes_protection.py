import sys
import os
import cv2
import numpy as np
from PyQt5.QtWidgets import QApplication, QLabel, QMainWindow
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QImage, QPixmap

class FullScreenPet(QMainWindow):
    def __init__(self, video_path):
        super().__init__()
        
        # 1. 基础配置：无边框、置顶、背景透明
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # 2. 检查文件
        if not os.path.exists(video_path):
            print(f"找不到文件: {video_path}")
            sys.exit()

        # 3. 倒计时逻辑 (34秒)
        self.count = 34
        self.countdown_label = QLabel(self)
        self.countdown_label.setFont(QFont("Arial", 120, QFont.Bold))
        self.countdown_label.setStyleSheet("""
            QLabel {
                color: white; 
                background-color: rgba(0, 0, 0, 150); 
                border-radius: 30px; 
                padding: 30px 50px;
            }
        """)
        self.countdown_label.setText(f"{self.count // 60}:{self.count % 60:02d}")
        self.countdown_label.move(200, 150) # 放在左侧上方
        self.countdown_label.adjustSize()
        self.countdown_label.raise_() # 确保在最上层
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_timer)
        self.timer.start(1000)

        # 4. 视频和绿幕处理
        self.label = QLabel(self)
        self.label.lower() # 视频层放到底层
        
        self.cap = cv2.VideoCapture(video_path)
        if not self.cap.isOpened():
            print(f"无法打开视频: {video_path}")
            sys.exit()
            
        vid_w = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        vid_h = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = self.cap.get(cv2.CAP_PROP_FPS)
        if fps <= 0:
            fps = 30
            
        screen_size = QApplication.desktop().screenGeometry().size()
        
        # 计算缩放比例，确保不失真
        ratio = min(screen_size.width() / vid_w, screen_size.height() / vid_h)
        self.new_width = int(vid_w * ratio)
        self.new_height = int(vid_h * ratio)
        
        self.label.resize(self.new_width, self.new_height)
        self.resize(screen_size)
        self.label.move((screen_size.width() - self.new_width) // 2, 
                        (screen_size.height() - self.new_height) // 2)

        # 保持对当前图像数组的引用，防止被垃圾回收导致闪退
        self.current_rgba = None
        
        self.video_timer = QTimer(self)
        self.video_timer.timeout.connect(self.next_frame)
        self.video_timer.start(int(1000 / fps))
        
        self.show()

    def next_frame(self):
        ret, frame = self.cap.read()
        if not ret:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = self.cap.read()
            if not ret:
                return
                
        # 先缩放再处理，减少像素计算量，提高流畅度
        frame = cv2.resize(frame, (self.new_width, self.new_height))
        
        # 绿幕去背逻辑 (Chroma Key)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # 定义绿色的 HSV 范围（通常剪映导出的绿幕纯度很高）
        lower_green = np.array([35, 40, 40])
        upper_green = np.array([85, 255, 255])
        mask = cv2.inRange(hsv, lower_green, upper_green)
        
        # 反转 mask，绿色变成 0 (透明)，其他变成 255 (不透明)
        mask_inv = cv2.bitwise_not(mask)
        
        # 可选：平滑边缘，消除绿边
        mask_inv = cv2.GaussianBlur(mask_inv, (3, 3), 0)
        
        # 分离 BGR
        b, g, r = cv2.split(frame)
        
        # 组合成 RGBA (注意 QImage 需要 RGB 顺序)
        self.current_rgba = cv2.merge((r, g, b, mask_inv))
        
        h, w, c = self.current_rgba.shape
        q_img = QImage(self.current_rgba.data, w, h, w * 4, QImage.Format_RGBA8888)
        self.label.setPixmap(QPixmap.fromImage(q_img))

    def update_timer(self):
        self.count -= 1
        self.countdown_label.setText(f"{self.count // 60}:{self.count % 60:02d}")
        self.countdown_label.adjustSize()
        if self.count <= 0:
            self.cleanup_and_quit()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.cleanup_and_quit()
            
    def cleanup_and_quit(self):
        if hasattr(self, 'cap'):
            self.cap.release()
        QApplication.quit()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    pet = FullScreenPet("张凌赫_绿幕.mp4")
    sys.exit(app.exec_())