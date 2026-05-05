import face_recognition
import numpy as np
import base64
import cv2
import pickle
from face_attendance.config import ENCODINGS_PATH, FACE_RECOGNITION_THRESHOLD

class FaceEngine:
    """
    The ML Core: Handles face detection, encoding, and comparison.
    """
    def __init__(self):
        self.known_encodings = []
        self.known_user_ids = []
        self.load_encodings()

    def base64_to_cv2(self, base64_string):
        """
        Converts browser base64 image data to OpenCV BGR format.
        ML Concept: Image Pre-processing.
        """
        # Remove the 'data:image/jpeg;base64,' prefix
        if "," in base64_string:
            base64_string = base64_string.split(",")[1]
        
        # Decode base64 bytes to numpy array
        img_data = base64.b64decode(base64_string)
        nparr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        return img

    def get_encoding(self, image_cv2):
        """
        Detects face and generates 128-D encoding.
        ML Concept: Feature Extraction.
        """
        # Convert BGR (OpenCV) to RGB (face_recognition library)
        rgb_img = cv2.cvtColor(image_cv2, cv2.COLOR_BGR2RGB)
        
        # Find all faces in the image
        # Using 'hog' model for CPU efficiency. 
        # For GPU, use 'cnn'.
        face_locations = face_recognition.face_locations(rgb_img, model="hog")
        
        if not face_locations:
            return None
        
        # Generate the 128 numbers for the first face found
        encodings = face_recognition.face_encodings(rgb_img, face_locations)
        return encodings[0] if encodings else None

    def save_new_face(self, user_id, encodings_list):
        """
        Averages multiple encodings into 1 master profile and saves to disk.
        ML Concept: Data Aggregation for Robustness.
        """
        # Compute the mean (average) of all 10 captured encodings
        master_encoding = np.mean(encodings_list, axis=0)
        
        # Add to local memory
        self.known_encodings.append(master_encoding)
        self.known_user_ids.append(user_id)
        
        # Persist to disk using Pickle (Serialization)
        data = {"encodings": self.known_encodings, "user_ids": self.known_user_ids}
        with open(ENCODINGS_PATH, "wb") as f:
            pickle.dump(data, f)
        
        return True

    def load_encodings(self):
        """
        Loads previously saved faces from disk into memory.
        """
        if ENCODINGS_PATH.exists():
            with open(ENCODINGS_PATH, "rb") as f:
                data = pickle.load(f)
                self.known_encodings = data["encodings"]
                self.known_user_ids = data["user_ids"]

    def recognize_face(self, face_encoding):
        """
        Compares a new face against all registered faces.
        ML Concept: Euclidean Distance Comparison.
        """
        if not self.known_encodings:
            return None, 1.0 # No faces registered
        
        # Calculate Euclidean distance between current face and all stored faces
        # face_distance returns a list of numbers. 0.0 = exact match.
        face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
        
        # Find the index of the smallest distance (best match)
        best_match_index = np.argmin(face_distances)
        confidence = face_distances[best_match_index]

        # Apply our strict threshold from config.py
        if confidence <= FACE_RECOGNITION_THRESHOLD:
            return self.known_user_ids[best_match_index], float(confidence)
        
        return None, float(confidence)

# Global instance
engine = FaceEngine()
