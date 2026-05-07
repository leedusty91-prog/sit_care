import cv2
import mediapipe as mp
import threading
import numpy as np
import time

class VisionModule:
    def __init__(self, callback):
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        self.cap = None
        self.running = False
        self.callback = callback # Callback to send landmarks to analyzer
        self.thread = None

    def start(self, camera_index=0):
        self.cap = cv2.VideoCapture(camera_index)
        self.running = True
        self.thread = threading.Thread(target=self._loop)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()
        if self.cap:
            self.cap.release()

    def _loop(self):
        last_process_time = 0
        last_landmarks = None
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                continue

            now = time.time()
            image = frame.copy()
            is_new_analysis = False

            # Only process ML 1 time per second to drastically save CPU
            if now - last_process_time >= 1.0:
                last_process_time = now
                is_new_analysis = True
                
                # Convert to RGB for MediaPipe
                rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                rgb_image.flags.writeable = False
                results = self.pose.process(rgb_image)
                last_landmarks = results.pose_landmarks

            # Draw the last known landmarks to keep preview smooth
            if last_landmarks:
                mp.solutions.drawing_utils.draw_landmarks(
                    image, last_landmarks, self.mp_pose.POSE_CONNECTIONS)
                    
            if is_new_analysis:
                landmarks_to_send = last_landmarks.landmark if last_landmarks else None
                self.callback(landmarks_to_send, image, True)
            else:
                self.callback(None, image, False)
