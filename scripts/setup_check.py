#!/usr/bin/env python3
"""
Setup verification script
Run this to check if everything is ready
"""

import sys
from pathlib import Path

def check_file(path, name):
    """Check if file exists"""
    if path.exists():
        size = path.stat().st_size / (1024 * 1024)
        print(f"   ✅ {name}: {size:.1f} MB")
        return True
    else:
        print(f"   ❌ {name}: Not found at {path}")
        return False

def check_directory(path, name):
    """Check if directory exists"""
    if path.exists() and path.is_dir():
        count = len(list(path.iterdir()))
        print(f"   ✅ {name}: {count} items")
        return True
    else:
        print(f"   ❌ {name}: Not found at {path}")
        return False

def main():
    print("=" * 60)
    print("Car & Pedestrian Detection System - Setup Check")
    print("=" * 60)
    
    # Paths
    base = Path(__file__).parent.parent
    model_path = base / "models" / "pretrained" / "car_pedestrian_model.pkl"
    kitti_images = base / "data" / "KITTI" / "images"
    kitti_labels = base / "data" / "KITTI" / "labels"
    
    # Check model
    print("\n📦 Checking Model File:")
    model_ok = check_file(model_path, "car_pedestrian_model.pkl")
    
    # Check KITTI data
    print("\n📁 Checking KITTI Dataset:")
    kitti_ok = check_directory(kitti_images, "KITTI/images") and check_directory(kitti_labels, "KITTI/labels")
    
    # Check Python packages
    print("\n📚 Checking Python Packages:")
    packages = ['flask', 'cv2', 'numpy', 'torch', 'ultralytics', 'psutil']
    packages_ok = True
    for pkg in packages:
        try:
            __import__(pkg if pkg != 'cv2' else 'cv2')
            print(f"   ✅ {pkg}")
        except ImportError:
            print(f"   ❌ {pkg} - Run: pip install -r requirements.txt")
            packages_ok = False
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY:")
    print("=" * 60)
    
    if model_ok and kitti_ok and packages_ok:
        print("✅ All checks passed! Ready to run.")
        print("\n🚀 Start the system:")
        print("   cd backend")
        print("   python app.py")
        return 0
    else:
        print("❌ Some checks failed. Please fix the issues above.")
        print("\n🔧 Fixes:")
        if not model_ok:
            print("   - Run: python scripts/create_pretrained_pkl.py")
        if not kitti_ok:
            print("   - Download KITTI from: https://github.com/ultralytics/assets/releases/download/v0.0.0/kitti.zip")
            print("   - Extract to: data/KITTI/")
        if not packages_ok:
            print("   - Run: pip install -r requirements.txt")
        return 1

if __name__ == "__main__":
    sys.exit(main())