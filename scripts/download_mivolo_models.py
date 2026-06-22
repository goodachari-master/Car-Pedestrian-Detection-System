#!/usr/bin/env python3
"""
Download MiVOLO V2 model files from HuggingFace Hub
Run this script ONCE after setting up the project
"""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

def main():
    print("=" * 60)
    print("Downloading MiVOLO V2 Models")
    print("=" * 60)
    
    project_root = Path(__file__).parent.parent
    model_dir = project_root / "models" / "mivolo"
    
    print(f"\n📁 Download location: {model_dir}")
    print("\n⚠️ Note: You may need to accept terms for these models")
    print("   If download fails, download manually from:")
    print("   - Detector: https://huggingface.co/iitolstykh/demo_yolov8_detector")
    print("   - Checkpoint: https://huggingface.co/iitolstykh/demo_xnet_volo_cross")
    
    try:
        from age_gender_engine import download_mivolo_models
        download_mivolo_models(model_dir)
        print("\n✅ Models ready!")
    except Exception as e:
        print(f"\n❌ Download failed: {e}")
        print("\n📥 Manual download instructions:")
        print("   1. Go to https://huggingface.co/iitolstykh/demo_yolov8_detector")
        print("   2. Download 'yolov8x_person_face.pt'")
        print("   3. Go to https://huggingface.co/iitolstykh/demo_xnet_volo_cross")
        print("   4. Download 'checkpoint-377.pth.tar'")
        print(f"   5. Place both files in: {model_dir}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())