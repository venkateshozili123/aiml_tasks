import cv2
import numpy as np
import base64
from ultralytics import YOLO
import os

class ObjectEngine:
    """
    Object Detection Engine using YOLOv11 (or v8).
    Handles real-time identification of items like bags, phones, etc.
    """
    def __init__(self, model_path='yolov8n.pt'):
        # Load the pre-trained YOLO model (downloads automatically if not present)
        # We use 'n' (nano) for speed in real-time web applications.
        self.model = YOLO(model_path)
        
        # Confidence threshold for detections
        self.conf_threshold = 0.4
        
    def base64_to_cv2(self, base64_string):
        """Converts browser base64 image data to OpenCV BGR format."""
        if "," in base64_string:
            base64_string = base64_string.split(",")[1]
        img_data = base64.b64decode(base64_string)
        nparr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        return img

    def detect_objects(self, frame):
        """
        Performs detection on a frame and returns results with bounding boxes.
        """
        # Run YOLO inference
        results = self.model(frame, verbose=False)[0]
        detections = []
        
        # Annotation colors (BGR)
        box_color = (0, 255, 127) # Spring Green
        text_color = (255, 255, 255) # White
        
        for box in results.boxes:
            conf = float(box.conf[0])
            if conf < self.conf_threshold:
                continue
                
            cls_id = int(box.cls[0])
            name = self.model.names[cls_id]
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            
            # Draw Bounding Box
            cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, 2)
            
            # Draw Label
            label = f"{name} {conf:.2f}"
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
            cv2.rectangle(frame, (x1, y1 - th - 10), (x1 + tw, y1), box_color, -1)
            cv2.putText(frame, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
            
            detections.append({
                "class": name,
                "confidence": conf,
                "bbox": [x1, y1, x2, y2]
            })
            
        return detections, frame

# Global instance
object_engine = ObjectEngine()
