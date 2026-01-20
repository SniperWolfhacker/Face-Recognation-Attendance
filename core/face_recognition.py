import cv2
import numpy as np
import mediapipe as mp
import insightface
from insightface.app import FaceAnalysis
from typing import List, Tuple, Optional

class FaceSystem:
    def __init__(self, use_gpu=False):
        # Initialize MediaPipe Face Mesh for better landmarks (used in liveness too)
        self.mp_face_mesh = mp.solutions.face_mesh
        self.face_mesh = self.mp_face_mesh.FaceMesh(
            static_image_mode=False,
            max_num_faces=5,
            refine_landmarks=True,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # Initialize InsightFace for embeddings (ArcFace)
        # using 'buffalo_l' (lighter) or 'buffalo_s'
        providers = ['CUDAExecutionProvider'] if use_gpu else ['CPUExecutionProvider']
        self.face_analysis = FaceAnalysis(name='buffalo_l', providers=providers)
        self.face_analysis.prepare(ctx_id=0, det_size=(640, 640))
        
        print("Face System Initialized")

    def get_landmarks(self, frame_rgb):
        """Returns MediaPipe landmarks."""
        results = self.face_mesh.process(frame_rgb)
        return results.multi_face_landmarks

    def get_embeddings(self, frame_bgr) -> List[dict]:
        """
        Detects faces and returns InsightFace objects containing embeddings.
        Returns a list of dicts with 'bbox', 'embedding', 'kps'.
        """
        faces = self.face_analysis.get(frame_bgr)
        processed_faces = []
        for face in faces:
            processed_faces.append({
                "bbox": face.bbox.astype(int).tolist(),
                "embedding": face.embedding.tolist(),
                "kps": face.kps.astype(int).tolist(),  # keypoints
                "score": float(face.det_score)
            })
        return processed_faces

    @staticmethod
    def cosine_similarity(embedding1, embedding2):
        """Computes cosine similarity between two embeddings."""
        e1 = np.array(embedding1)
        e2 = np.array(embedding2)
        return np.dot(e1, e2) / (np.linalg.norm(e1) * np.linalg.norm(e2))
