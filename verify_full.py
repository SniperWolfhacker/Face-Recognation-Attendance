import sys
print(f"Python: {sys.executable}")

print("--- Checking NumPy ---")
try:
    import numpy as np
    print(f"NumPy version: {np.__version__}")
except ImportError as e:
    print(f"NumPy Failed: {e}")

print("\n--- Checking MediaPipe ---")
try:
    import mediapipe as mp
    print(f"MediaPipe version: {mp.__version__}")
    print(f"Solutions: {mp.solutions}")
    print("MP FaceMesh avail: ", mp.solutions.face_mesh)
except ImportError as e:
    print(f"MediaPipe Failed: {e}")
except AttributeError as e:
    print(f"MediaPipe Attribute Error: {e}")

print("\n--- Checking InsightFace (ONNXRuntime) ---")
try:
    import insightface
    import onnxruntime
    print(f"InsightFace version: {insightface.__version__}")
    print(f"ONNXRuntime version: {onnxruntime.__version__}")
    
    # Try dummy inference init
    from insightface.app import FaceAnalysis
    app = FaceAnalysis(name='antelopev2', root='.', allowed_modules=['detection']) # strict setup
    print("InsightFace App initialized object.")
except ImportError as e:
    print(f"InsightFace Failed: {e}")
except Exception as e:
    print(f"InsightFace Error: {e}")
