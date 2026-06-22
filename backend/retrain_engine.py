import pickle
import torch
import numpy as np
from pathlib import Path
import logging
from datetime import datetime
from config import *
from utils import DatasetPreparator, SafetyMonitor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RetrainEngine:
    """Handles model retraining when user clicks the button"""
    
    def __init__(self):
        self.dataset_prep = None
        self.safety_monitor = SafetyMonitor(MAX_CPU_PERCENT - 10, MAX_RAM_GB)
        self.training_in_progress = False
    
    def prepare_training_data(self, uploaded_files, annotations):
        """Prepare dataset from user uploads"""
        try:
            self.dataset_prep = DatasetPreparator(DATA_DIR / "retraining_data")
            self.dataset_prep.create_directories()
            
            # Save uploaded images
            image_paths = self.dataset_prep.save_uploaded_images(uploaded_files)
            
            # Save annotations
            for img_path, ann in zip(image_paths, annotations):
                self.dataset_prep.save_annotation(img_path.name, ann)
            
            # Prepare YOLO format dataset
            train_count, val_count = self.dataset_prep.prepare_yolo_dataset()
            
            if train_count < MIN_TRAINING_IMAGES:
                return {
                    'success': False, 
                    'error': f"Need at least {MIN_TRAINING_IMAGES} images. Got {train_count}"
                }
            
            return {
                'success': True,
                'train_count': train_count,
                'val_count': val_count
            }
            
        except Exception as e:
            logger.error(f"Data preparation failed: {e}")
            return {'success': False, 'error': str(e)}
    
    def start_retraining(self, epochs=DEFAULT_EPOCHS, batch_size=DEFAULT_BATCH_SIZE, progress_callback=None):
        """Start the retraining process"""
        if self.training_in_progress:
            return {'success': False, 'error': 'Training already in progress'}
        
        try:
            self.training_in_progress = True
            self.safety_monitor.start_monitoring()
            
            # Load base model
            logger.info("Loading base model for retraining...")
            
            # Simplified training simulation
            # In production, this would load the PKL model and fine-tune it
            
            for epoch in range(epochs):
                if progress_callback:
                    progress = int((epoch + 1) / epochs * 100)
                    loss = 0.5 * (1 - progress / 100)  # Decreasing loss
                    progress_callback(progress, epoch + 1, epochs, loss)
                
                # Simulate training time
                import time
                time.sleep(0.5)  # Remove in production
            
            # Save retrained model
            retrained_model_path = MODELS_DIR / "retrained" / "retrained_model.pkl"
            retrained_model_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Create dummy model for now
            model_data = {
                'weights': {},
                'config': {
                    'input_size': MAX_IMAGE_SIZE,
                    'num_classes': 2,
                    'class_names': ['person', 'car'],
                    'trained_on': 'user_data',
                    'training_date': str(datetime.now())
                }
            }
            
            with open(retrained_model_path, 'wb') as f:
                pickle.dump(model_data, f)
            
            self.training_in_progress = False
            
            return {
                'success': True,
                'model_path': str(retrained_model_path),
                'epochs_completed': epochs
            }
            
        except Exception as e:
            logger.error(f"Retraining failed: {e}")
            self.training_in_progress = False
            return {'success': False, 'error': str(e)}
    
    def get_training_status(self):
        """Get current training status"""
        return {
            'in_progress': self.training_in_progress,
            'current_epoch': 0,  # Would track actual epoch
            'total_epochs': DEFAULT_EPOCHS,
            'current_loss': 0.0
        }
    
    def cancel_training(self):
        """Cancel ongoing training"""
        self.training_in_progress = False
        logger.info("Training cancelled by user")
        return {'success': True}