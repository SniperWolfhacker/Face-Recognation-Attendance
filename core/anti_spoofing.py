import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy.spatial import distance as dist
import time

# --- PyTorch MiniFASNet Architecture (Simplified) ---
# A lightweight model structure for texture-based spoof detection.
class MiniFASNet(nn.Module):
    def __init__(self, num_classes=3): # Real, Print, Replay
        super(MiniFASNet, self).__init__()
        self.conv1 = nn.Conv2d(3, 32, kernel_size=3, stride=2, padding=1)
        self.bn1 = nn.BatchNorm2d(32)
        self.conv2 = nn.Conv2d(32, 64, kernel_size=3, stride=2, padding=1)
        self.bn2 = nn.BatchNorm2d(64)
        self.conv3 = nn.Conv2d(64, 128, kernel_size=3, stride=2, padding=1)
        self.bn3 = nn.BatchNorm2d(128)
        self.avgpool = nn.AdaptiveAvgPool2d((1, 1))
        self.fc = nn.Linear(128, num_classes)
        self.relu = nn.ReLU(inplace=True)

    def forward(self, x):
        x = self.relu(self.bn1(self.conv1(x)))
        x = self.relu(self.bn2(self.conv2(x)))
        x = self.relu(self.bn3(self.conv3(x)))
        x = self.avgpool(x)
        x = x.view(x.size(0), -1)
        x = self.fc(x)
        return x

class LivenessDetector:
    def __init__(self, model_path=None):
        self.device = torch.device('cpu')
        
        # Load texture model if available, else None
        self.texture_model = MiniFASNet()
        if model_path:
            try:
                state_dict = torch.load(model_path, map_location=self.device)
                self.texture_model.load_state_dict(state_dict)
                self.texture_model.eval()
                print("Liveness Texture Model Loaded.")
            except Exception as e:
                print(f"Warning: Could not load liveness model: {e}")
                self.texture_model = None
        else:
            print("No liveness model path provided. Using Blink-Only mode mostly.")
            self.texture_model = None

        # Blink constants
        self.EYE_AR_THRESH = 0.25 # If EAR < 0.25, eye is closed
        self.EYE_AR_CONSEC_FRAMES = 3 # Number of frames eye must be closed
        self.blink_counter = 0
        self.total_blinks = 0
        self.last_blink_time = time.time()
        
    def get_eye_aspect_ratio(self, eye):
        # eye points: p1..p6
        # Vertical distances
        A = dist.euclidean(eye[1], eye[5])
        B = dist.euclidean(eye[2], eye[4])
        # Horizontal distance
        C = dist.euclidean(eye[0], eye[3])
        ear = (A + B) / (2.0 * C)
        return ear

    def check_blink(self, landmarks):
        """
        Returns True if a blink just occurred.
        landmarks: mediapipe face mesh landmarks (normalized).
        """
        # Indices for eyes in MediaPipe Face Mesh
        # Left eye: 362, 385, 387, 263, 373, 380 (approx for 6 pt)
        # We need specific indices for EAR. 
        # MediaPipe Canonical:
        # LEFT_EYE = [33, 160, 158, 133, 153, 144] 
        # RIGHT_EYE = [362, 385, 387, 263, 373, 380]
        
        # Convert landmarks to simple list of (x,y)
        # Note: calling function should handle coordinate conversion if needed, 
        # but here we deal with normalized or pixel vals. EAR is ratio so scale doesn't matter much if uniform.
        
        left_indices = [33, 160, 158, 133, 153, 144]
        right_indices = [362, 385, 387, 263, 373, 380]
        
        left_eye = [landmarks[i] for i in left_indices]
        right_eye = [landmarks[i] for i in right_indices]
        
        # Helper to convert to numpy
        def to_np(lm): return np.array([lm.x, lm.y])
        
        left_ear = self.get_eye_aspect_ratio([to_np(p) for p in left_eye])
        right_ear = self.get_eye_aspect_ratio([to_np(p) for p in right_eye])
        
        avg_ear = (left_ear + right_ear) / 2.0
        
        blinked = False
        if avg_ear < self.EYE_AR_THRESH:
            self.blink_counter += 1
        else:
            if self.blink_counter >= self.EYE_AR_CONSEC_FRAMES:
                self.total_blinks += 1
                self.last_blink_time = time.time()
                blinked = True
            self.blink_counter = 0
            
        return blinked, avg_ear

    def detect_liveness(self, face_img, landmarks=None):
        """
        Combined liveness check.
        Returns: (is_real: bool, confidence: float, info: str)
        """
        score = 0.0
        info = []
        
        # 1. Texture Check (if model exists)
        if self.texture_model:
            try:
                # Preprocess face_img
                img = cv2.resize(face_img, (128, 128))
                img = img.astype("float32") / 255.0
                img = np.transpose(img, (2, 0, 1))
                img = np.expand_dims(img, 0)
                img_tensor = torch.from_numpy(img).to(self.device)
                
                with torch.no_grad():
                    preds = self.texture_model(img_tensor)
                    probs = F.softmax(preds, dim=1)
                    # Assuming Class 0 = Real, 1 = Spoof
                    real_score = probs[0][0].item()
                    
                score = real_score
                if real_score > 0.7:
                    info.append("Texture: Real")
                else:
                    info.append("Texture: Fake")
            except:
                pass
        else:
            score = 0.5 # Neutral if no model
            
        # 2. Blink Check (Logic based)
        # This requires continuous tracking, so we return the state
        # The client loop handles the temporal accumulation.
        # Here we just say "Liveness requires Blink"
        
        return score, info

