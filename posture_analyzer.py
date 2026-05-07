import time
from collections import deque

class PostureAnalyzer:
    def __init__(self):
        self.calibrated = False
        self.baseline = {}
        self.last_alert_time = 0
        self.alert_cooldown = 60 # seconds between consecutive alerts
        self.sitting_start_time = None
        self.is_present = False
        self.absence_start_time = None
        
        self.max_sitting_duration = 45 * 60 # 45 minutes
        self.bad_posture_threshold = 3 * 60 # 3 minutes of continuous bad posture
        self.bad_posture_start_time = None
        
        # History for smoothing (moving average)
        self.history_size = 5 # frames to average (now equals 5 seconds since we run at 1 FPS)
        self.history = {
            'eye_distance': deque(maxlen=self.history_size),
            'nose_y': deque(maxlen=self.history_size),
            'normalized_neck_length': deque(maxlen=self.history_size),
            'shoulder_tilt': deque(maxlen=self.history_size)
        }
        
    def _check_visibility(self, landmarks, indices):
        for idx in indices:
            # Check if landmark visibility is above a minimum confidence threshold
            if hasattr(landmarks[idx], 'visibility') and landmarks[idx].visibility < 0.6:
                return False
        return True

    def calibrate(self, landmarks):
        if not landmarks:
            return False
            
        if not self._check_visibility(landmarks, [0, 2, 5, 7, 8, 11, 12]):
            return False # Cannot calibrate if occluded
            
        nose = landmarks[0]
        left_eye = landmarks[2]
        right_eye = landmarks[5]
        left_ear = landmarks[7]
        right_ear = landmarks[8]
        left_shoulder = landmarks[11]
        right_shoulder = landmarks[12]
        
        eye_distance = abs(left_eye.x - right_eye.x)
        shoulder_width = abs(left_shoulder.x - right_shoulder.x)
        
        avg_ear_y = (left_ear.y + right_ear.y) / 2.0
        avg_shoulder_y = (left_shoulder.y + right_shoulder.y) / 2.0
        neck_length = abs(avg_ear_y - avg_shoulder_y)

        # Normalize neck length by eye distance (makes it distance-independent)
        normalized_neck_length = neck_length / eye_distance if eye_distance > 0 else 0
        
        # Shoulder tilt: absolute difference in y, normalized by shoulder width
        shoulder_tilt = abs(left_shoulder.y - right_shoulder.y) / shoulder_width if shoulder_width > 0 else 0
        
        self.baseline = {
            'eye_distance': eye_distance,
            'nose_y': nose.y,
            'normalized_neck_length': normalized_neck_length,
            'shoulder_tilt': shoulder_tilt,
            'shoulder_width': shoulder_width
        }
        self.calibrated = True
        
        # Clear history on calibration
        for key in self.history:
            self.history[key].clear()
        self.bad_posture_start_time = None
            
        return True

    def analyze(self, landmarks, is_pro=False):
        if not landmarks or not self._check_visibility(landmarks, [0, 2, 5, 7, 8, 11, 12]):
            if self.is_present:
                if not self.absence_start_time:
                    self.absence_start_time = time.time()
                elif time.time() - self.absence_start_time > 30: # Away for 30s
                    self.is_present = False
                    self.sitting_start_time = None
                    self.bad_posture_start_time = None
                    # clear history
                    for key in self.history:
                        self.history[key].clear()
            return None # No one in frame or heavily occluded

        # Person is present
        self.absence_start_time = None
        if not self.is_present:
            self.is_present = True
            self.sitting_start_time = time.time()
            self.bad_posture_start_time = None
            
        alerts = []
        current_time = time.time()
        
        # Check prolonged sitting (Pro Feature)
        if is_pro and self.sitting_start_time and current_time - self.sitting_start_time > self.max_sitting_duration:
            if current_time - self.last_alert_time > self.alert_cooldown:
                alerts.append("该起立活动一下了")
                self.last_alert_time = current_time
                self.sitting_start_time = current_time 
        
        if not self.calibrated:
            return alerts
            
        nose = landmarks[0]
        left_eye = landmarks[2]
        right_eye = landmarks[5]
        left_ear = landmarks[7]
        right_ear = landmarks[8]
        left_shoulder = landmarks[11]
        right_shoulder = landmarks[12]
        
        current_eye_distance = abs(left_eye.x - right_eye.x)
        current_nose_y = nose.y
        avg_ear_y = (left_ear.y + right_ear.y) / 2.0
        avg_shoulder_y = (left_shoulder.y + right_shoulder.y) / 2.0
        current_neck_length = abs(avg_ear_y - avg_shoulder_y)
        
        current_normalized_neck_length = current_neck_length / current_eye_distance if current_eye_distance > 0 else 0
        current_shoulder_width = abs(left_shoulder.x - right_shoulder.x)
        current_shoulder_tilt = abs(left_shoulder.y - right_shoulder.y) / current_shoulder_width if current_shoulder_width > 0 else 0

        # Append to history
        self.history['eye_distance'].append(current_eye_distance)
        self.history['nose_y'].append(current_nose_y)
        self.history['normalized_neck_length'].append(current_normalized_neck_length)
        self.history['shoulder_tilt'].append(current_shoulder_tilt)
        
        # We need a full history buffer to make confident smoothed decisions
        if len(self.history['eye_distance']) < self.history_size:
            return alerts
            
        # Calculate moving averages
        smooth_eye_distance = sum(self.history['eye_distance']) / self.history_size
        smooth_nose_y = sum(self.history['nose_y']) / self.history_size
        smooth_neck_length = sum(self.history['normalized_neck_length']) / self.history_size
        smooth_shoulder_tilt = sum(self.history['shoulder_tilt']) / self.history_size

        is_bad_posture = False
        
        # 1. Proximity: Leaning forward (Free Feature)
        if self.baseline['eye_distance'] > 0:
            proximity_ratio = smooth_eye_distance / self.baseline['eye_distance']
            if proximity_ratio > 1.25:
                is_bad_posture = True

        # 2. Slouching down (Pro Feature)
        if is_pro and (smooth_nose_y - self.baseline['nose_y']) > 0.08:
            is_bad_posture = True

        # 3. Neck slouch / Text neck (Free Feature)
        if self.baseline['normalized_neck_length'] > 0:
            neck_ratio = smooth_neck_length / self.baseline['normalized_neck_length']
            if neck_ratio < 0.75:
                is_bad_posture = True
                
        # 4. Shoulder Tilt (Pro Feature)
        if is_pro:
            tilt_diff = abs(smooth_shoulder_tilt - self.baseline['shoulder_tilt'])
            if tilt_diff > 0.12:
                is_bad_posture = True
            
        # Time-based tracking
        if is_bad_posture:
            if self.bad_posture_start_time is None:
                self.bad_posture_start_time = current_time
            elif current_time - self.bad_posture_start_time >= self.bad_posture_threshold:
                if current_time - self.last_alert_time > self.alert_cooldown:
                    alerts.append("请保持正确坐姿")
                    self.last_alert_time = current_time
        else:
            self.bad_posture_start_time = None 
                
        return alerts
