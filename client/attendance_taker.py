import cv2
import requests
import numpy as np
import time
from datetime import datetime
import sys
import os
from threading import Thread

# Add parent dir to path to import core
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.face_recognition import FaceSystem
from core.anti_spoofing import LivenessDetector

API_URL = "http://127.0.0.1:8000"

class VideoStream:
    """Threaded Video Capture for high performance"""
    def __init__(self, src=0):
        self.stream = cv2.VideoCapture(src)
        self.stream.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.stream.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        # Check actual FPS
        self.fps = self.stream.get(cv2.CAP_PROP_FPS)
        print(f"Camera Hardware FPS: {self.fps}")

        (self.grabbed, self.frame) = self.stream.read()
        self.stopped = False

    def start(self):
        self.thread = Thread(target=self.update, args=())
        self.thread.daemon = True
        self.thread.start()
        return self

    def update(self):
        while not self.stopped:
            if not self.grabbed:
                self.stop()
            else:
                (self.grabbed, self.frame) = self.stream.read()

    def read(self):
        return self.frame

    def stop(self):
        self.stopped = True
        try:
            # Wait for thread to finish (max 1s)
            if hasattr(self, 'thread') and self.thread.is_alive():
                self.thread.join(timeout=1.0)
        except: pass
        
        # Only then release
        if self.stream.isOpened():
            self.stream.release()

class AttendanceClient:
    def __init__(self):
        self.face_system = FaceSystem(use_gpu=False)
        self.liveness_detector = LivenessDetector() # Tries to load model, else blink only
        
        self.known_users = [] # List of {id, name, embedding}
        self.load_users()
        
        self.marked_users = set() # Local cache to avoid spamming API
        
        # Blink State
        self.blink_status = {} # user_index -> last_blink_time
        
        print("Attendance Client Ready.")

    def load_users(self):
        try:
            resp = requests.get(f"{API_URL}/users/embeddings", timeout=2.0)
            if resp.status_code == 200:
                self.known_users = resp.json()
                print(f"Loaded {len(self.known_users)} users.")
            else:
                print("Failed to load users from API.")
        except Exception as e:
            print(f"Connection Error: {e}")

    def recognize(self, face_embedding):
        max_score = 0
        best_user = None
        
        if not self.known_users:
            return None, 0.0

        # Create matrix for fast compute
        known_embs = np.array([u['embedding'] for u in self.known_users])
        emb = np.array(face_embedding)
        norm_emb = emb / np.linalg.norm(emb)
        
        norm_known = known_embs / np.linalg.norm(known_embs, axis=1, keepdims=True)
        
        scores = np.dot(norm_known, norm_emb)
        idx = np.argmax(scores)
        max_score = scores[idx]
        
        if max_score > 0.5: # Threshold
            return self.known_users[idx], max_score
        return None, max_score

    def draw_rounded_rect(self, img, pt1, pt2, color, thickness=1, r=15, alpha=0.3):
        """Draws a rounded rectangle with transparent fill."""
        x1, y1 = pt1
        x2, y2 = pt2
        
        # 1. Create Overlay for Transparency
        overlay = img.copy()
        
        # Fill standard rect for background glass
        cv2.rectangle(overlay, (x1+r, y1), (x2-r, y2), color, -1)
        cv2.rectangle(overlay, (x1, y1+r), (x2, y2-r), color, -1)
        cv2.ellipse(overlay, (x1+r, y1+r), (r, r), 180, 0, 90, color, -1)
        cv2.ellipse(overlay, (x2-r, y1+r), (r, r), 270, 0, 90, color, -1)
        cv2.ellipse(overlay, (x2-r, y2-r), (r, r), 0, 0, 90, color, -1)
        cv2.ellipse(overlay, (x1+r, y2-r), (r, r), 90, 0, 90, color, -1)
        
        # Apply Alpha
        cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0, img)
        
        # 2. Draw Curve Borders (Solid)
        cv2.line(img, (x1 + r, y1), (x2 - r, y1), color, thickness)
        cv2.line(img, (x1 + r, y2), (x2 - r, y2), color, thickness)
        cv2.line(img, (x1, y1 + r), (x1, y2 - r), color, thickness)
        cv2.line(img, (x2, y1 + r), (x2, y2 - r), color, thickness)
        
        cv2.ellipse(img, (x1 + r, y1 + r), (r, r), 180, 0, 90, color, thickness)
        cv2.ellipse(img, (x2 - r, y1 + r), (r, r), 270, 0, 90, color, thickness)
        cv2.ellipse(img, (x2 - r, y2 - r), (r, r), 0, 0, 90, color, thickness)
        cv2.ellipse(img, (x1 + r, y2 - r), (r, r), 90, 0, 90, color, thickness)

    def draw_glass_rect(self, frame, bbox, color, label, sublabel=None):
        x1, y1, x2, y2 = bbox
        
        # Draw the main glass bubble
        self.draw_rounded_rect(frame, (x1, y1), (x2, y2), color, thickness=2, r=20, alpha=0.15)
        
        # Header Bubble (Name Tag) - Floating above
        font = cv2.FONT_HERSHEY_DUPLEX
        font_scale = 0.6
        (w, h), _ = cv2.getTextSize(label, font, font_scale, 1)
        
        tx1 = x1
        ty1 = y1 - 35
        tx2 = x1 + w + 20
        ty2 = y1 - 5
        
        # Draw Header Bubble
        self.draw_rounded_rect(frame, (tx1, ty1), (tx2, ty2), color, thickness=1, r=10, alpha=0.7)
        
        # Text
        cv2.putText(frame, label, (x1 + 10, y1 - 12), font, font_scale, (255,255,255), 1, cv2.LINE_AA)
        
        # Sublabel (Status) - Floating below
        if sublabel:
            (ws, hs), _ = cv2.getTextSize(sublabel, font, 0.5, 1)
            sx1 = x1
            sy1 = y2 + 5
            sx2 = x1 + ws + 20
            sy2 = y2 + 35
            
            self.draw_rounded_rect(frame, (sx1, sy1), (sx2, sy2), (50, 50, 50), thickness=1, r=10, alpha=0.7)
            cv2.putText(frame, sublabel, (x1 + 10, y2 + 25), font, 0.5, (255,255,255), 1, cv2.LINE_AA)

    def get_video_frame(self):
        """Yields processed frames for Streamlit integration"""
        # Start Threaded Stream
        print("Starting Threaded Video Stream (Unified Mode)...")
        vs = VideoStream(src=0).start()
        time.sleep(1.0) # Warm up
        
        frame_count = 0
        process_every = 3 
        
        cached_faces = [] 
        
        try:
            while True:
                display_frame = vs.read()
                if display_frame is None: break
                
                display_frame = cv2.flip(display_frame, 1)
                process_frame = display_frame.copy() 
                
                frame_count += 1
                
                # --- HEAVY PROCESSING ---
                if frame_count % process_every == 0:
                    current_faces = self.face_system.get_embeddings(process_frame)
                    mp_landmarks = self.face_system.get_landmarks(cv2.cvtColor(process_frame, cv2.COLOR_BGR2RGB))
                    
                    processed_results = []
                    
                    for i, face in enumerate(current_faces):
                        bbox = face['bbox']
                        embedding = face['embedding']
                        
                        is_real = False
                        blink_info = "Checking Eyes..."
                        
                        if mp_landmarks:
                            lm = mp_landmarks[0].landmark
                            did_blink, avg_ear = self.liveness_detector.check_blink(lm)
                            if did_blink: self.blink_status[i] = time.time()
                            
                            if time.time() - self.blink_status.get(i, 0) < 10.0:
                                is_real = True
                                blink_info = "LIVE"
                            else:
                                blink_info = "BLINK NOW"
                        
                        # Recognize
                        user, score = self.recognize(embedding)
                        
                        processed_results.append({
                            "bbox": [int(b) for b in bbox],
                            "user": user,
                            "score": score,
                            "is_real": is_real,
                            "info": blink_info
                        })
                    
                    cached_faces = processed_results

                # --- DRAWING ---
                for res in cached_faces:
                    bbox = res['bbox']
                    user = res['user']
                    score = res['score']
                    is_real = res['is_real']
                    info = res['info']
                    
                    if user:
                        name = user['name']
                        if is_real:
                            color = (0, 255, 127) # Spring Green
                            status_text = f"{info} | {int(score*100)}%"
                            
                            if user['user_id'] not in self.marked_users:
                                if frame_count % (process_every*10) == 0:
                                    try:
                                        def send_mark_request(uid, scr):
                                            try:
                                                payload = {"user_id": uid, "confidence": float(scr), "liveness_score": 1.0}
                                                requests.post(f"{API_URL}/attendance/mark", json=payload, timeout=2.0)
                                            except: pass

                                        # Thread mechanism to preventing blocking UI loop
                                        Thread(target=send_mark_request, args=(user['user_id'], score)).start()
                                        
                                        self.marked_users.add(user['user_id'])
                                    except: pass
                            else:
                                status_text += " | MARKED"
                        else:
                            color = (0, 165, 255) # Orange
                            status_text = f"{info}"
                    else:
                        name = "Unknown"
                        color = (0, 69, 255)
                        status_text = "..."

                    self.draw_glass_rect(display_frame, bbox, color, name, status_text)

                # Return frame (RGB for Streamlit)
                yield cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)

        finally:
            vs.stop()

    def run(self):
        # ... [Keep existing run method for legacy standalone mode if needed, 
        # but technically we are unifying. Let's keep it for fallback.]
        # Start Threaded Stream
        print("Starting Threaded Video Stream...")
        vs = VideoStream(src=0).start()
        time.sleep(1.0) # Warm up
        
        frame_count = 0
        process_every = 3 
        
        cached_faces = [] 
        
        # FPS Calculation
        prev_time = 0
        
        try:
            print("Client Running. Press 'q' to quit.")
            while True:
                # 1. Grab frame (Instant from thread)
                display_frame = vs.read()
                if display_frame is None: break
                
                # Make a copy for processing to not block the stream
                display_frame = cv2.flip(display_frame, 1)
                process_frame = display_frame.copy() 
                
                frame_count += 1
                
                # --- HEAVY PROCESSING ---
                if frame_count % process_every == 0:
                    current_faces = self.face_system.get_embeddings(process_frame)
                    mp_landmarks = self.face_system.get_landmarks(cv2.cvtColor(process_frame, cv2.COLOR_BGR2RGB))
                    
                    processed_results = []
                    
                    for i, face in enumerate(current_faces):
                        bbox = face['bbox']
                        embedding = face['embedding']
                        
                        # Liveness
                        is_real = False
                        blink_info = "Checking Eyes..."
                        
                        if mp_landmarks:
                            lm = mp_landmarks[0].landmark
                            did_blink, avg_ear = self.liveness_detector.check_blink(lm)
                            if did_blink: self.blink_status[i] = time.time()
                            
                            if time.time() - self.blink_status.get(i, 0) < 10.0:
                                is_real = True
                                blink_info = "LIVE"
                            else:
                                blink_info = "BLINK NOW"
                        
                        # Recognize
                        user, score = self.recognize(embedding)
                        
                        processed_results.append({
                            "bbox": [int(b) for b in bbox],
                            "user": user,
                            "score": score,
                            "is_real": is_real,
                            "info": blink_info
                        })
                    
                    cached_faces = processed_results

                # --- DRAWING (Fast) ---
                for res in cached_faces:
                    bbox = res['bbox']
                    user = res['user']
                    score = res['score']
                    is_real = res['is_real']
                    info = res['info']
                    
                    if user:
                        name = user['name']
                        if is_real:
                            color = (0, 255, 127) # Spring Green
                            status_text = f"{info} | {int(score*100)}%"
                            
                            if user['user_id'] not in self.marked_users:
                                if frame_count % (process_every*10) == 0:
                                    try:
                                        payload = {"user_id": user['user_id'], "confidence": float(score), "liveness_score": 1.0}
                                        requests.post(f"{API_URL}/attendance/mark", json=payload, timeout=1.0)
                                        self.marked_users.add(user['user_id'])
                                        print(f"Marked: {name}")
                                    except: pass
                            else:
                                status_text += " | MARKED"
                        else:
                            color = (0, 165, 255) # Orange
                            status_text = f"{info}"
                    else:
                        name = "Unknown"
                        color = (0, 69, 255)
                        status_text = "..."

                    self.draw_glass_rect(display_frame, bbox, color, name, status_text)

                # FPS Counter
                curr_time = time.time()
                fps = 1 / (curr_time - prev_time)
                prev_time = curr_time
                cv2.putText(display_frame, f"FPS: {int(fps)}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

                cv2.imshow("Face Attendance [Liquid UI]", display_frame)
                
                key = cv2.waitKey(1)
                if key == ord('q'): break
                elif key == ord('r'): self.load_users()

        finally:
            vs.stop()
            cv2.destroyAllWindows()

if __name__ == "__main__":
    client = AttendanceClient()
    client.run()
