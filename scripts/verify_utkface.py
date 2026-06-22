#!/usr/bin/env python3
"""
Verify UTKFace dataset is correctly placed and formatted
UTKFace filename format: age_gender_race_timestamp.jpg [citation:8]
- age: 0-116 years
- gender: 0 (male), 1 (female)
- race: 0-4 (White, Black, Asian, Indian, Others)
"""

import re
from pathlib import Path

def verify_utkface():
    print("=" * 60)
    print("UTKFace Dataset Verification")
    print("=" * 60)
    
    project_root = Path(__file__).parent.parent
    utkface_path = project_root / "data" / "UTKFace"
    
    if not utkface_path.exists():
        print(f"\n❌ UTKFace folder not found at: {utkface_path}")
        print("\n📁 Please create the folder and extract UTKFace images:")
        print(f"   mkdir -p {utkface_path}")
        print("   # Extract your UTKFace ZIP file into this folder")
        return False
    
    # Count images with valid UTKFace naming pattern
    # Pattern: age_gender_race_timestamp.jpg [citation:8]
    pattern = re.compile(r'^(\d+)_(\d+)_(\d+)_\d+\.jpg$')
    
    valid_images = []
    invalid_images = []
    
    for img in utkface_path.glob('*.jpg'):
        match = pattern.match(img.name)
        if match:
            age, gender, race = int(match.group(1)), int(match.group(2)), int(match.group(3))
            valid_images.append((img.name, age, gender, race))
        else:
            invalid_images.append(img.name)
    
    print(f"\n📁 Location: {utkface_path}")
    print(f"📊 Total images: {len(valid_images) + len(invalid_images)}")
    print(f"✅ Valid UTKFace format: {len(valid_images)}")
    
    if invalid_images:
        print(f"⚠️ Invalid format: {len(invalid_images)} (may not follow UTKFace naming)")
    
    if valid_images:
        print("\n📝 Sample valid filenames:")
        for name, age, gender, race in valid_images[:5]:
            gender_str = "Male" if gender == 0 else "Female"
            print(f"   {name} → Age: {age}, Gender: {gender_str}, Race: {race}")
        
        # Statistics
        ages = [age for _, age, _, _ in valid_images]
        genders = [gender for _, _, gender, _ in valid_images]
        
        print(f"\n📊 Dataset Statistics:")
        print(f"   Age range: {min(ages)} - {max(ages)} years")
        print(f"   Male: {genders.count(0)}, Female: {genders.count(1)}")
        
        print("\n✅ UTKFace dataset is ready for fine-tuning!")
        return True
    else:
        print("\n⚠️ No images found with UTKFace naming pattern")
        print("   Expected format: age_gender_race_timestamp.jpg")
        print("   Example: 80_0_0_20170111205541652.jpg")
        return False

if __name__ == "__main__":
    verify_utkface()