import mediapipe as mp
try:
    print("Checking mp.solutions...")
    print(mp.solutions)
    print("mp.solutions.face_mesh available!")
except AttributeError:
    print("FAIL: mp.solutions missing")

import sys
print(sys.executable)
