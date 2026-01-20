import sys
import os

print(f"Python executable: {sys.executable}")
try:
    import mediapipe as mp
    print(f"MediaPipe file: {mp.__file__}")
    print("Attempting to access mp.solutions...")
    print(mp.solutions)
    print("Success!")
except Exception as e:
    print(f"Error: {e}")
    print("Dir(mp):", dir(mp))
    
    print("\nAttempting explicit import:")
    try:
        import mediapipe.python.solutions as solutions
        print("Explicit import succeeded!")
        print(solutions)
    except Exception as e2:
        print(f"Explicit import failed: {e2}")

print("\nsys.path:")
for p in sys.path:
    print(p)
