import cv2
import numpy as np

cap = cv2.VideoCapture("张凌赫_绿幕.mp4")
ret, frame = cap.read()
if ret:
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    lower_green = np.array([35, 40, 40])
    upper_green = np.array([85, 255, 255])
    mask = cv2.inRange(hsv, lower_green, upper_green)
    mask_inv = cv2.bitwise_not(mask)
    b, g, r = cv2.split(frame)
    rgba = cv2.merge((r, g, b, mask_inv))
    print(f"Shape: {rgba.shape}")
else:
    print("Failed to read video")
