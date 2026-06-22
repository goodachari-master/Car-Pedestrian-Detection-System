import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base paths
BASE_DIR = Path(__file__).parent.parent
MODELS_DIR = BASE_DIR / "models"
PRETRAINED_DIR = MODELS_DIR / "pretrained"
DATA_DIR = BASE_DIR / "data"
TEMP_DIR = DATA_DIR / "temp_uploads"
OUTPUT_DIR = BASE_DIR / "output"

# Model paths
PRETRAINED_MODEL_PATH = Path(os.getenv('PRETRAINED_MODEL_PATH', MODELS_DIR / "pretrained" / "car_pedestrian_model.pkl"))
RETRAINED_MODEL_PATH = Path(os.getenv('RETRAINED_MODEL_PATH', MODELS_DIR / "retrained" / "retrained_model.pkl"))

# Server settings
FLASK_PORT = int(os.getenv('FLASK_PORT', 5001))
FLASK_HOST = os.getenv('FLASK_HOST', '0.0.0.0')
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'

# Detection settings
CONFIDENCE_THRESHOLD = float(os.getenv('CONFIDENCE_THRESHOLD', 0.5))
PERSON_THRESHOLD = float(os.getenv('PERSON_THRESHOLD', 0.5))
CAR_THRESHOLD = float(os.getenv('CAR_THRESHOLD', 0.5))
MAX_IMAGE_SIZE = tuple(map(int, os.getenv('MAX_IMAGE_SIZE', '640,480').split(',')))
MAX_FPS = int(os.getenv('MAX_FPS', 5))

# Class definitions (COCO standard)
CLASSES = {
    0: "person",
    2: "car"
}

# Colors for bounding boxes (BGR format)
COLORS = {
    "person": (0, 0, 255),    # Red
    "car": (0, 255, 0)         # Green
}

# Safety limits
MAX_CPU_PERCENT = int(os.getenv('MAX_CPU_PERCENT', 90))
MAX_RAM_GB = float(os.getenv('MAX_RAM_GB', 16.0))

# Training settings
MIN_TRAINING_IMAGES = int(os.getenv('MIN_TRAINING_IMAGES', 50))
DEFAULT_EPOCHS = int(os.getenv('DEFAULT_EPOCHS', 50))
DEFAULT_BATCH_SIZE = int(os.getenv('DEFAULT_BATCH_SIZE', 8))

# File upload settings
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.mp4', '.avi', '.mov'}
MAX_UPLOAD_SIZE_MB = 50

# ... (existing config remains the same) ...

# ========== ADD THESE LINES ==========

# MiVOLO V2 Settings for Age/Gender Detection
MIVOLO_ENABLED = True                    # Set to False to disable
MIVOLO_MODEL_DIR = BASE_DIR / "models" / "mivolo"
MIVOLO_DETECTOR_WEIGHTS = MIVOLO_MODEL_DIR / "yolov8x_person_face.pt"
MIVOLO_CHECKPOINT = MIVOLO_MODEL_DIR / "model_imdb_cross_person_4.22_99.46.pth.tar"  # Note: exact filename [citation:6]

# Age/Gender Display Settings
AGE_GENDER_CONFIDENCE_THRESHOLD = 0.5
AGE_PRECISION = 1  # Decimal places for age display

# UTKFace Dataset Path (for fine-tuning, optional)
UTKFACE_PATH = BASE_DIR / "data" / "UTKFace"