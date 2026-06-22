import cv2
import numpy as np
from pathlib import Path
import logging
from datetime import datetime
from config import *
from utils import ModelLoader, SafetyMonitor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class InferenceEngine:
    """Handles all detection operations using pretrained PKL model"""
    
    def __init__(self):
        self.model = None
        self.safety_monitor = SafetyMonitor(MAX_CPU_PERCENT, MAX_RAM_GB)
        self.load_model()
    
    def load_model(self):
        """Load the pretrained PKL model"""
        try:
            self.model = ModelLoader(PRETRAINED_MODEL_PATH)
            self.safety_monitor.start_monitoring()
            logger.info("✅ Inference engine ready")
            return True
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False
    
    def detect_image(self, image_path):
        """Detect cars and pedestrians in a single image"""
        try:
            # Read image
            img = cv2.imread(str(image_path))
            if img is None:
                raise ValueError(f"Cannot read image: {image_path}")
            
            # Resize for performance while maintaining aspect ratio
            h, w = img.shape[:2]
            target_w, target_h = MAX_IMAGE_SIZE
            scale = min(target_w / w, target_h / h)
            new_w, new_h = int(w * scale), int(h * scale)
            img = cv2.resize(img, (new_w, new_h))
            original_h, original_w = img.shape[:2]
            
            # Run detection
            detections = self.model.predict(img)
            
            # Draw bounding boxes
            for det in detections:
                x1, y1, x2, y2 = det['bbox']
                label = f"{det['class']}: {det['confidence']:.2f}"
                color = COLORS.get(det['class'], (255, 255, 255))
                
                # Draw rectangle
                cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
                # Draw label background
                (label_w, label_h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)
                cv2.rectangle(img, (x1, y1 - label_h - 5), (x1 + label_w, y1), color, -1)
                # Draw label text
                cv2.putText(img, label, (x1, y1 - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
            
            # Save result
            output_subdir = Path("inference") / "images"
            full_output_dir = OUTPUT_DIR / output_subdir
            full_output_dir.mkdir(parents=True, exist_ok=True)
            
            output_filename = f"detected_{image_path.name}"
            full_output_path = full_output_dir / output_filename
            cv2.imwrite(str(full_output_path), img)
            
            # Statistics
            stats = {
                'cars': sum(1 for d in detections if d['class'] == 'car'),
                'persons': sum(1 for d in detections if d['class'] == 'person'),
                'total': len(detections)
            }
            
            logger.info(f"Detection complete: {stats}")
            
            return {
                'success': True,
                'detections': detections,
                'stats': stats,
                'output_path': str(output_subdir / output_filename),
                'image_data': cv2.imencode('.jpg', img)[1].tolist(),
                'resized_image': img  # Return the resized image object for further processing
            }
            
        except Exception as e:
            logger.error(f"Detection failed: {e}")
            return {'success': False, 'error': str(e)}
    
    def detect_video(self, video_path, progress_callback=None):
        """Process video frame by frame"""
        try:
            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                raise ValueError(f"Cannot open video: {video_path}")
            
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            process_interval = max(1, fps // MAX_FPS)
            
            # Output video
            output_subdir = Path("inference") / "videos"
            full_output_dir = OUTPUT_DIR / output_subdir
            full_output_dir.mkdir(parents=True, exist_ok=True)
            
            output_filename = f"detected_{video_path.name}"
            full_output_path = full_output_dir / output_filename
            
            # Using mp4v as it's faster and more reliable during high CPU load
            # We will rely on browser refresh/cache busting
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(str(full_output_path), fourcc, min(fps, MAX_FPS), MAX_IMAGE_SIZE)
            
            frame_count = 0
            processed_frames = 0
            
            # Use lists to store counts for statistical smoothing
            car_counts = []
            person_counts = []
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_count % process_interval == 0:
                    frame = cv2.resize(frame, MAX_IMAGE_SIZE)
                    detections = self.model.predict(frame)
                    
                    current_frame_cars = 0
                    current_frame_persons = 0
                    
                    # Draw detections
                    for det in detections:
                        x1, y1, x2, y2 = det['bbox']
                        color = COLORS.get(det['class'], (255, 255, 255))
                        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                        
                        if det['class'] == 'car':
                            current_frame_cars += 1
                        else:
                            current_frame_persons += 1
                    
                    # Store counts for this frame
                    car_counts.append(current_frame_cars)
                    person_counts.append(current_frame_persons)
                    
                    out.write(frame)
                    processed_frames += 1
                    
                    if progress_callback:
                        progress = int((frame_count / total_frames) * 100)
                        # Provide a temporary peak during processing
                        temp_peak = {
                            'cars': max(car_counts) if car_counts else 0,
                            'persons': max(person_counts) if person_counts else 0
                        }
                        progress_callback(progress, temp_peak)
                
                frame_count += 1
            
            cap.release()
            out.release()
            
            # Calculate stabilized results (robust peak detection)
            # We take the maximum count that appeared in at least 2 frames
            # to filter out single-frame glitches while still being sensitive.
            def get_stabilized_max(counts):
                if not counts: return 0
                if len(counts) < 2: return counts[0]
                
                sorted_counts = sorted(counts)
                # Take the max count that appeared more than once if possible
                # Otherwise take the 90th percentile
                max_val = sorted_counts[-1]
                if counts.count(max_val) >= 2:
                    return max_val
                
                idx = int(len(sorted_counts) * 0.90)
                return sorted_counts[min(idx, len(sorted_counts) - 1)]

            final_cars = get_stabilized_max(car_counts)
            final_persons = get_stabilized_max(person_counts)

            return {
                'success': True,
                'output_path': str(output_subdir / output_filename),
                'stats': {
                    'cars': int(final_cars),
                    'persons': int(final_persons),
                    'total': int(final_cars + final_persons)
                },
                'total_frames': processed_frames
            }
            
        except Exception as e:
            logger.error(f"Video processing failed: {e}")
            return {'success': False, 'error': str(e)}