import warnings
import os
import sys
import cv2
import sys

sys.modules['cv2'] = cv2
_ = cv2.__version__
_ = hasattr(cv2, 'imshow')

import numpy as np
import time
import threading
import platform

import logging
logging.getLogger('ultralytics').setLevel(logging.ERROR)

try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except (ImportError, AttributeError) as e:
    YOLO_AVAILABLE = False
    print(f"Error: Failed to import ultralytics: {e}")
    print("Please ensure opencv-python is properly installed: pip install opencv-python")
    sys.exit(1)

try:
    import pygame
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    sys.stdout = open(os.devnull, 'w')
    sys.stderr = open(os.devnull, 'w')
    pygame.mixer.init()
    sys.stdout = old_stdout
    sys.stderr = old_stderr
    SOUND_AVAILABLE = True
except ImportError:
    SOUND_AVAILABLE = False
    print("Warning: pygame not available. Using system beep instead.")
except Exception:
    if 'old_stdout' in locals():
        sys.stdout = old_stdout
    if 'old_stderr' in locals():
        sys.stderr = old_stderr
    SOUND_AVAILABLE = False
    print("Warning: pygame initialization failed. Using system beep instead.")


class ProcrastinationInhibitor:
    def __init__(self, confidence_threshold=0.2, alarm_duration=1.0, alarm_interval=0.1):
        self.confidence_threshold = confidence_threshold
        self.alarm_duration = alarm_duration
        self.alarm_interval = alarm_interval
        
        print("Loading YOLO model (this may take a moment on first run)...")
        old_stderr = sys.stderr
        sys.stderr = open(os.devnull, 'w')
        try:
            self.model = YOLO('yolov8n.pt')
        finally:
            sys.stderr = old_stderr
        print("Model loaded successfully!")
        
        self.phone_class_id = 67
        
        self.phone_detected_start_time = None
        self.phone_detected = False
        self.alarm_active = False
        self.alarm_thread = None
        
        self.cap = None
        
    def detect_phone(self, frame):
        try:
            results = self.model(frame, verbose=False)
            for result in results:
                boxes = result.boxes
                if boxes is not None and len(boxes) > 0:
                    for box in boxes:
                        try:
                            class_id = int(box.cls[0].item() if hasattr(box.cls[0], 'item') else box.cls[0])
                            confidence = float(box.conf[0].item() if hasattr(box.conf[0], 'item') else box.conf[0])
                            
                            if class_id == self.phone_class_id and confidence >= self.confidence_threshold:
                                return True, box, confidence
                        except (IndexError, AttributeError, TypeError) as e:
                            continue
            
            return False, None, 0.0
        except Exception as e:
            print(f"Detection error (non-fatal): {e}")
            return False, None, 0.0
    
    def play_alarm(self):
        while self.alarm_active:
            if SOUND_AVAILABLE:
                try:
                    sample_rate = 22050
                    duration = 0.2
                    frequency = 800
                    frames = int(duration * sample_rate)
                    arr = np.zeros((frames, 2), dtype=np.float32)
                    for i in range(frames):
                        arr[i][0] = np.sin(2 * np.pi * frequency * i / sample_rate)
                        arr[i][1] = arr[i][0]
                    sound = pygame.sndarray.make_sound((arr * 32767).astype(np.int16))
                    sound.play()
                    time.sleep(self.alarm_interval)
                except Exception as e:
                    print(f"Error playing sound: {e}")
                    self.system_beep()
            else:
                self.system_beep()
            time.sleep(self.alarm_interval)
    
    def system_beep(self):
        if platform.system() == "Darwin":
            import os
            os.system("afplay /System/Library/Sounds/Glass.aiff 2>/dev/null || say beep")
        elif platform.system() == "Linux":
            import os
            os.system("paplay /usr/share/sounds/freedesktop/stereo/alarm-clock-elapsed.oga 2>/dev/null || beep")
        else:  # Windows
            import winsound
            winsound.Beep(800, 200)
    
    def start_alarm(self):
        if not self.alarm_active:
            self.alarm_active = True
            self.alarm_thread = threading.Thread(target=self.play_alarm, daemon=True)
            self.alarm_thread.start()
            print("Phone detected!")
    
    def stop_alarm(self):
        if self.alarm_active:
            self.alarm_active = False
            print("Good! Phone removed. Back to work.")
    
    def draw_text_with_background(self, frame, text, position, font_scale, color, thickness, bg_color, padding=10):
        font = cv2.FONT_HERSHEY_SIMPLEX
        (text_width, text_height), baseline = cv2.getTextSize(text, font, font_scale, thickness)
        
        x, y = position
        overlay = frame.copy()
        cv2.rectangle(overlay, 
                     (x - padding, y - text_height - padding), 
                     (x + text_width + padding, y + baseline + padding),
                     bg_color, -1)
        alpha = 0.7
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
        
        cv2.putText(frame, text, (x, y), font, font_scale, color, thickness)
        return text_height + baseline + padding * 2
    
    def draw_progress_bar(self, frame, progress, position, size, color, bg_color):
        x, y = position
        width, height = size
        
        cv2.rectangle(frame, (x, y), (x + width, y + height), bg_color, -1)
        progress_width = int(width * progress)
        if progress_width > 0:
            cv2.rectangle(frame, (x, y), (x + progress_width, y + height), color, -1)
        cv2.rectangle(frame, (x, y), (x + width, y + height), (255, 255, 255), 2)
    
    def process_frame(self, frame):
        current_time = time.time()
        
        phone_detected, box, confidence = self.detect_phone(frame)
        
        if phone_detected:
            if box is not None:
                try:
                    xyxy = box.xyxy[0]
                    if hasattr(xyxy, 'cpu'):
                        xyxy = xyxy.cpu()
                    if hasattr(xyxy, 'numpy'):
                        xyxy = xyxy.numpy()
                    x1, y1, x2, y2 = xyxy
                    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                    
                    box_color = (0, 0, 255) 
                    cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, 3)
                    corner_length = 20
                    thickness = 3

                    cv2.line(frame, (x1, y1), (x1 + corner_length, y1), box_color, thickness)
                    cv2.line(frame, (x1, y1), (x1, y1 + corner_length), box_color, thickness)

                    cv2.line(frame, (x2, y1), (x2 - corner_length, y1), box_color, thickness)
                    cv2.line(frame, (x2, y1), (x2, y1 + corner_length), box_color, thickness)

                    cv2.line(frame, (x1, y2), (x1 + corner_length, y2), box_color, thickness)
                    cv2.line(frame, (x1, y2), (x1, y2 - corner_length), box_color, thickness)

                    cv2.line(frame, (x2, y2), (x2 - corner_length, y2), box_color, thickness)
                    cv2.line(frame, (x2, y2), (x2, y2 - corner_length), box_color, thickness)
                    
                    label_text = f"PHONE DETECTED {confidence:.0%}"
                    self.draw_text_with_background(
                        frame, label_text, (x1, y1 - 15), 
                        0.7, (255, 255, 255), 2, (0, 0, 255), padding=8
                    )
                except Exception as e:
                    pass
            
            if self.phone_detected_start_time is None:
                self.phone_detected_start_time = current_time
            
            elapsed = current_time - self.phone_detected_start_time
            if elapsed >= self.alarm_duration and not self.phone_detected:
                self.phone_detected = True
                self.start_alarm()
        else:
            if self.phone_detected_start_time is not None:
                self.phone_detected_start_time = None
                self.phone_detected = False
                self.stop_alarm()
        
        h, w = frame.shape[:2]
        
        panel_x, panel_y = 20, 20
        y_offset = panel_y
        
        if phone_detected:
            status_text = "PHONE DETECTED"
            status_color = (0, 0, 255)
            bg_color = (0, 0, 150) 
        else:
            status_text = "ALL CLEAR"
            status_color = (0, 255, 0) 
            bg_color = (0, 150, 0)
        
        full_status = f"{status_text}"
        text_height = self.draw_text_with_background(
            frame, full_status, (panel_x, y_offset + 40),
            1.1, status_color, 3, bg_color, padding=15
        )
        y_offset += text_height + 10
        
        if self.phone_detected_start_time and not self.alarm_active:
            elapsed = current_time - self.phone_detected_start_time
            countdown = max(0, self.alarm_duration - elapsed)
            progress = 1.0 - (countdown / self.alarm_duration) if self.alarm_duration > 0 else 0
            
            countdown_text = f"Alarm in: {countdown:.1f}s"
            text_height = self.draw_text_with_background(
                frame, countdown_text, (panel_x, y_offset + 40),
                0.9, (255, 200, 0), 2, (50, 50, 50), padding=12
            )
            y_offset += text_height + 10
            
            bar_x, bar_y = panel_x, y_offset + 40
            bar_width, bar_height = 300, 25
            self.draw_progress_bar(
                frame, progress, (bar_x, bar_y), 
                (bar_width, bar_height), 
                (0, 165, 255), (40, 40, 40)
            )
            y_offset += bar_height + 20
        
        if self.alarm_active:
            pulse = int(255 * (0.5 + 0.5 * np.sin(current_time * 5)))
            alarm_color = (0, 0, pulse)
            bg_color = (0, 0, min(200, pulse // 2))
            
            alarm_text = "PUT PHONE AWAY"
            text_height = self.draw_text_with_background(
                frame, alarm_text, (panel_x, y_offset + 40),
                1.2, alarm_color, 3, bg_color, padding=20
            )
            y_offset += text_height + 10
        
        info_text = "Press 'Q' to quit"
        info_y = h - 30
        self.draw_text_with_background(
            frame, info_text, (panel_x, info_y),
            0.7, (200, 200, 200), 2, (0, 0, 0), padding=8
        )
        
        return frame
    
    def run(self):
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            print("Error: Could not open camera")
            return
        
        print("Starting Procrastination Inhibitor")
        print("Press 'q' to quit")
        print(f"Alarm will trigger after {self.alarm_duration} seconds of phone detection")
        
        try:
            while True:
                ret, frame = self.cap.read()
                if not ret:
                    print("Error: Could not read frame")
                    break

                frame = cv2.flip(frame, 1)
                frame = self.process_frame(frame)
                cv2.imshow('Procrastination Inhibitor', frame)
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
                    
        except KeyboardInterrupt:
            print("\nShutting down...")
        finally:
            self.stop_alarm()
            if self.cap:
                self.cap.release()
            cv2.destroyAllWindows()
            print("Application closed.")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Procrastination Inhibitor - Stay focused!')
    parser.add_argument('--confidence', type=float, default=0.2,
                       help='Confidence threshold for phone detection (0.0-1.0, default: 0.2)')
    parser.add_argument('--duration', type=float, default=0.5,
                       help='Seconds of phone detection before alarm (default: 1.0)')
    parser.add_argument('--interval', type=float, default=0.1,
                       help='Seconds between alarm beeps (default: 0.1)')
    
    args = parser.parse_args()
    
    app = ProcrastinationInhibitor(
        confidence_threshold=args.confidence,
        alarm_duration=args.duration,
        alarm_interval=args.interval
    )
    
    app.run()


if __name__ == "__main__":
    main()

