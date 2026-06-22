import cv2
import os
import json
import shutil
from pathlib import Path
import logging
import random

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DatasetPreparator:
    """Prepares user-uploaded images for retraining"""
    
    def __init__(self, data_dir):
        self.data_dir = Path(data_dir)
        self.images_dir = self.data_dir / "uploaded_images"
        self.annotations_dir = self.data_dir / "annotations"
        self.processed_dir = self.data_dir / "processed"
        self.train_dir = self.processed_dir / "train"
        self.val_dir = self.processed_dir / "val"
    
    def create_directories(self):
        """Create all necessary directories"""
        for dir_path in [self.images_dir, self.annotations_dir, 
                        self.train_dir, self.val_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
        logger.info("✅ Dataset directories created")
    
    def save_uploaded_images(self, files):
        """Save uploaded images to disk"""
        saved_paths = []
        for file in files:
            if file.filename:
                filepath = self.images_dir / file.filename
                file.save(str(filepath))
                saved_paths.append(filepath)
                logger.info(f"Saved: {file.filename}")
        return saved_paths
    
    def save_annotation(self, image_name, annotations):
        """Save bounding box annotations as JSON"""
        annotation_path = self.annotations_dir / f"{Path(image_name).stem}.json"
        with open(annotation_path, 'w') as f:
            json.dump(annotations, f, indent=2)
        logger.info(f"Saved annotations for: {image_name}")
    
    def prepare_yolo_dataset(self, train_ratio=0.8):
        """Convert to YOLO format for training"""
        # Create train/val split
        all_images = list(self.images_dir.glob("*.{jpg,jpeg,png}"))
        random.shuffle(all_images)
        
        split_idx = int(len(all_images) * train_ratio)
        train_images = all_images[:split_idx]
        val_images = all_images[split_idx:]
        
        # Copy to train/val folders
        for img in train_images:
            shutil.copy(img, self.train_dir / img.name)
        for img in val_images:
            shutil.copy(img, self.val_dir / img.name)
        
        # Create YAML config
        yaml_content = f"""
path: {self.processed_dir}
train: train
val: val

nc: 2
names: ['person', 'car']
"""
        with open(self.processed_dir / "dataset.yaml", 'w') as f:
            f.write(yaml_content)
        
        logger.info(f"✅ Dataset prepared: {len(train_images)} train, {len(val_images)} val")
        return len(train_images), len(val_images)
    
    def cleanup(self):
        """Clean up temporary files"""
        for dir_path in [self.images_dir, self.annotations_dir]:
            shutil.rmtree(dir_path, ignore_errors=True)
            dir_path.mkdir(exist_ok=True)
        logger.info("🧹 Dataset directory cleaned")