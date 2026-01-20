import requests
import cv2
import numpy as np
import io

# Create a dummy image (black square)
img = np.zeros((300, 300, 3), dtype=np.uint8)
# Draw a white circle to simulate a "face" so it's not empty, 
# though FaceAnalysis needs a real face. 
# We just want to see if the server CRASHES or returns a message.
# Ideally we need a real face for "register" to succeed, but for debugging a crash (500), any image might trigger the library load.
# Let's try to pass a valid image structure.
_, img_encoded = cv2.imencode('.jpg', img)
img_bytes = img_encoded.tobytes()

url = "http://localhost:8000/users/register"
params = {"name": "TestUser"}
files = {"file": ("test.jpg", img_bytes, "image/jpeg")}

try:
    print(f"Sending POST to {url}...")
    resp = requests.post(url, params=params, files=files)
    print(f"Status Code: {resp.status_code}")
    print("Response Text:")
    print(resp.text)
except Exception as e:
    print(f"Connection Failed: {e}")
