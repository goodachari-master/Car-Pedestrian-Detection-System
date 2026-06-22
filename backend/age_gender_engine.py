"""
Age and Gender Detection Engine using MiVOLO V2
Official implementation based on https://github.com/WildChlamydia/MiVOLO [citation:1][citation:6]
"""

import torch
import cv2
import numpy as np
from pathlib import Path
import logging
from typing import List, Dict, Tuple, Optional, Any

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AgeGenderEngine:
    """
    MiVOLO V2 wrapper for age and gender estimation
    Uses face and body crops for state-of-the-art accuracy [citation:1]
    """
    
    def __init__(self, model_dir: Path, device: str = "cpu"):
        self.model_dir = Path(model_dir)
        self.detector_path = self.model_dir / "yolov8x_person_face.pt"
        # Try both common checkpoint names
        self.checkpoint_path = self.model_dir / "model_imdb_cross_person_4.22_99.46.pth.tar"
        if not self.checkpoint_path.exists():
            self.checkpoint_path = self.model_dir / "checkpoint-377.pth.tar"
            
        self.device = device
        
        self.predictor = None
        self.load_model()
    
    def load_model(self):
        """Load MiVOLO V2 predictor from local files [citation:6]"""
        try:
            # Check if model files exist
            if not self.detector_path.exists():
                raise FileNotFoundError(f"Detector not found: {self.detector_path}")
            if not self.checkpoint_path.exists():
                raise FileNotFoundError(f"Checkpoint not found: {self.checkpoint_path}")
            
            # Allow MiVOLO models for PyTorch 2.6+ security check
            import torch
            try:
                # Add potential globals for MiVOLO/Volo/Timm models
                import torch.nn as nn
                from timm.models.layers import StdConv2d
                from ultralytics.nn.modules import Conv
                # Add a broad list of modules to avoid the weights_only error
                torch.serialization.add_safe_globals([
                    nn.modules.container.Sequential, 
                    StdConv2d,
                    Conv,
                    nn.modules.conv.Conv2d,
                    nn.modules.batchnorm.BatchNorm2d,
                    nn.modules.activation.ReLU,
                    nn.modules.container.ModuleList,
                    nn.modules.linear.Linear,
                    nn.modules.dropout.Dropout,
                    nn.modules.pooling.AdaptiveAvgPool2d
                ])
            except (ImportError, AttributeError):
                pass
            
            # Attempt to import MiVOLO components
            try:
                # Try relative import from current directory
                import sys
                sys.path.insert(0, str(Path(__file__).parent.parent))
                from mivolo.predictor import Predictor
                from mivolo.model.mi_volo import MiVOLO
                from mivolo.model.yolo_detector import Detector
            except ImportError:
                # Try direct import
                from mivolo.predictor import Predictor
            
            # Configure predictor (matches official demo config [citation:6])
            class Cfg:
                def __init__(self, detector_weights, checkpoint, device):
                    self.detector_weights = str(detector_weights)
                    self.checkpoint = str(checkpoint)
                    self.device = device
                    self.with_persons = True
                    self.disable_faces = False
                    self.draw = False
            
            cfg = Cfg(self.detector_path, self.checkpoint_path, self.device)
            self.predictor = Predictor(cfg)
            
            logger.info(f"✅ MiVOLO V2 loaded successfully")
            logger.info(f"   Detector: {self.detector_path.name}")
            logger.info(f"   Checkpoint: {self.checkpoint_path.name}")
            logger.info(f"   Device: {self.device}")
            
            # Test with dummy image to verify
            test_img = np.zeros((384, 384, 3), dtype=np.uint8)
            self.predictor.recognize(test_img)
            logger.info("   Model test successful")
            
        except Exception as e:
            logger.error(f"Failed to load MiVOLO V2: {e}")
            raise
    
    def predict_all_in_image(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Run MiVOLO on the entire image and return all detected age/gender results.
        This is more accurate than cropping as it preserves full context and face visibility.
        """
        try:
            # Run MiVOLO on the full image
            result, _ = self.predictor.recognize(image)
            
            final_results = []
            for i in range(result.n_objects):
                if result.ages[i] is not None:
                    # Get bbox
                    bbox = result.get_bbox_by_ind(i).cpu().numpy().tolist()
                    
                    final_results.append({
                        'age': round(float(result.ages[i]), 1),
                        'gender': result.genders[i],
                        'gender_confidence': round(float(result.gender_scores[i]), 2),
                        'bbox': bbox,
                        'is_face': i in result.get_bboxes_inds("face")
                    })
            return final_results
        except Exception as e:
            logger.error(f"Full image MiVOLO prediction failed: {e}")
            return []

    def predict_multiple(self, image: np.ndarray, 
                          person_bboxes: List[List[int]]) -> List[Optional[Dict[str, Any]]]:
        """
        Predict age/gender for multiple persons in an image.
        Optimized: Runs MiVOLO once on the full image and matches results.
        """
        # Step 1: Get all MiVOLO results from full image
        all_mivolo_results = self.predict_all_in_image(image)
        
        # Step 2: Match each input person_bbox to the best MiVOLO result
        matched_results = []
        for p_bbox in person_bboxes:
            best_match = None
            max_iou = 0.3 # Minimum IoU to consider a match
            
            px1, py1, px2, py2 = p_bbox
            p_area = (px2 - px1) * (py2 - py1)
            
            for mv_res in all_mivolo_results:
                mx1, my1, mx2, my2 = mv_res['bbox']
                
                # Calculate IoU or simple intersection over person area
                ix1 = max(px1, mx1)
                iy1 = max(py1, my1)
                ix2 = min(px2, mx2)
                iy2 = min(py2, my2)
                
                if ix1 < ix2 and iy1 < iy2:
                    intersection = (ix2 - ix1) * (iy2 - iy1)
                    # Use IoU relative to the person box
                    iou = intersection / p_area
                    
                    # Faces are smaller and inside person boxes, so they might have low IoU
                    # but they are very reliable. If it's a face and inside the person box, prioritize it.
                    if mv_res['is_face']:
                        # Check if face center is inside person box
                        cx, cy = (mx1 + mx2) / 2, (my1 + my2) / 2
                        if px1 <= cx <= px2 and py1 <= cy <= py2:
                            # Higher priority for faces
                            iou += 0.5 
                    
                    if iou > max_iou:
                        max_iou = iou
                        best_match = mv_res
            
            if best_match:
                matched_results.append({
                    'age': best_match['age'],
                    'gender': best_match['gender'],
                    'gender_confidence': best_match['gender_confidence']
                })
            else:
                matched_results.append(None)
        
        valid_count = sum(1 for r in matched_results if r is not None)
        logger.info(f"Age/Gender matched: {valid_count}/{len(person_bboxes)} persons")
        return matched_results


def download_mivolo_models(model_dir: Path, use_auth_token: str = None):
    """
    Download MiVOLO V2 model files from HuggingFace Hub
    Matches official HuggingFace space implementation [citation:6]
    """
    from huggingface_hub import hf_hub_download
    
    model_dir = Path(model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    
    print("📥 Downloading MiVOLO V2 detector...")
    detector_path = hf_hub_download(
        repo_id="iitolstykh/demo_yolov8_detector",
        filename="yolov8x_person_face.pt",
        local_dir=model_dir,
        use_auth_token=use_auth_token
    )
    
    print("📥 Downloading MiVOLO V2 age/gender checkpoint...")
    checkpoint_path = hf_hub_download(
        repo_id="iitolstykh/demo_xnet_volo_cross",
        filename="model_imdb_cross_person_4.22_99.46.pth.tar",
        local_dir=model_dir,
        use_auth_token=use_auth_token
    )
    
    print(f"✅ Models downloaded to: {model_dir}")
    return detector_path, checkpoint_path