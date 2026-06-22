from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS
import os
import json
from pathlib import Path

# ========== PATCH TORCH.LOAD FOR PYTORCH 2.6+ COMPATIBILITY ==========
import torch
original_torch_load = torch.load
def patched_torch_load(*args, **kwargs):
    if 'weights_only' not in kwargs:
        kwargs['weights_only'] = False
    return original_torch_load(*args, **kwargs)
torch.load = patched_torch_load
# =====================================================================
from werkzeug.utils import secure_filename
import base64
import cv2

from config import *
from inference_engine import InferenceEngine
from retrain_engine import RetrainEngine
from voice_announcer import voice_announcer
import uuid
import threading
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Job management for long-running video tasks
jobs = {}

# Configure Flask to serve frontend files
FRONTEND_DIR = BASE_DIR / "frontend"
app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path='')
CORS(app)

# Initialize engines
inference_engine = InferenceEngine()
retrain_engine = RetrainEngine()

# Ensure directories exist
TEMP_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

@app.route('/')
def index():
    """Serve the frontend index.html"""
    return send_from_directory(app.static_folder, 'index.html')

def allowed_file(filename):
    """Check if file extension is allowed"""
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'model_loaded': inference_engine.model is not None})

@app.route('/output/<path:filename>')
def serve_output(filename):
    """Serve processed images and videos"""
    return send_from_directory(OUTPUT_DIR, filename)

@app.route('/detect', methods=['POST'])
def detect():
    """Detect objects in uploaded image or video"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = TEMP_DIR / filename
        file.save(str(filepath))
        
        # Determine file type
        is_video = filename.lower().endswith(('.mp4', '.avi', '.mov', '.mkv'))
        
        if is_video:
            # For videos, start a background job to prevent timeouts
            job_id = str(uuid.uuid4())
            jobs[job_id] = {'status': 'processing', 'progress': 0, 'result': None}
            
            def run_video_job(jid, path):
                try:
                    def update_progress(p, stats):
                        jobs[jid]['progress'] = p
                        jobs[jid]['stats'] = stats
                    
                    res = inference_engine.detect_video(path, progress_callback=update_progress)
                    jobs[jid]['status'] = 'completed'
                    jobs[jid]['result'] = res
                    
                    # Announce video results
                    if res['success']:
                        voice_announcer.announce(
                            res['stats']['cars'],
                            res['stats']['persons']
                        )
                    # Clean up video after processing
                    if path.exists():
                        path.unlink()
                except Exception as e:
                    jobs[jid]['status'] = 'failed'
                    jobs[jid]['error'] = str(e)
                    if path.exists():
                        path.unlink()
            
            thread = threading.Thread(target=run_video_job, args=(job_id, filepath))
            thread.start()
            
            return jsonify({'success': True, 'async': True, 'job_id': job_id})
        else:
            # For images, process synchronously as it's fast
            try:
                result = inference_engine.detect_image(filepath)
                # Clean up image
                if filepath.exists():
                    filepath.unlink()
                
                if result['success']:
                    # Announce results via server-side voice
                    voice_announcer.announce(
                        result['stats']['cars'],
                        result['stats']['persons']
                    )
                    return jsonify(result)
                else:
                    return jsonify({'error': result.get('error', 'Detection failed')}), 500
            except Exception as e:
                if filepath.exists():
                    filepath.unlink()
                return jsonify({'error': str(e)}), 500
                
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/job/<job_id>', methods=['GET'])
def get_job_status(job_id):
    """Check status of a background video job"""
    job = jobs.get(job_id)
    if not job:
        return jsonify({'error': 'Job not found'}), 404
    return jsonify(job)

@app.route('/voice/announce', methods=['POST']) 
def custom_announce(): 
    """Endpoint for custom voice announcements""" 
    data = request.json 
    message = data.get('message', '') 
    if message: 
        voice_announcer.announce_custom(message) 
        return jsonify({'success': True}) 
    return jsonify({'error': 'No message provided'}), 400 
 
@app.route('/voice/test', methods=['GET']) 
def test_voice(): 
    """Test voice functionality""" 
    voice_announcer.announce_custom("Voice system is working properly.") 
    return jsonify({'success': True})

@app.route('/retrain/prepare', methods=['POST'])
def prepare_retraining():
    """Prepare dataset for retraining"""
    try:
        if 'files' not in request.files:
            return jsonify({'error': 'No files provided'}), 400
        
        files = request.files.getlist('files')
        annotations = json.loads(request.form.get('annotations', '[]'))
        
        result = retrain_engine.prepare_training_data(files, annotations)
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify({'error': result.get('error', 'Preparation failed')}), 500
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/retrain/start', methods=['POST'])
def start_retraining():
    """Start the retraining process"""
    try:
        data = request.json
        epochs = data.get('epochs', DEFAULT_EPOCHS)
        batch_size = data.get('batch_size', DEFAULT_BATCH_SIZE)
        
        # Start training in background (simplified)
        result = retrain_engine.start_retraining(epochs, batch_size)
        
        if result['success']:
            return jsonify(result)
        else:
            return jsonify({'error': result.get('error', 'Training failed')}), 500
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/retrain/status', methods=['GET'])
def get_training_status():
    """Get training status"""
    return jsonify(retrain_engine.get_training_status())

@app.route('/retrain/cancel', methods=['POST'])
def cancel_training():
    """Cancel ongoing training"""
    return jsonify(retrain_engine.cancel_training())

@app.route('/system/status', methods=['GET'])
def system_status():
    """Get system resource status"""
    return jsonify(inference_engine.safety_monitor.get_system_status())

# ... (existing imports remain the same) ...

# ========== ADD THESE IMPORTS ==========
from age_gender_engine import AgeGenderEngine
from config import MIVOLO_ENABLED, MIVOLO_MODEL_DIR
from voice_announcer import voice_announcer

# ========== INITIALIZE AGE/GENDER ENGINE ==========
age_gender_engine = None
if MIVOLO_ENABLED:
    try:
        age_gender_engine = AgeGenderEngine(MIVOLO_MODEL_DIR, device="cpu")
        logger.info("✅ Age/Gender detection engine ready")
    except Exception as e:
        logger.warning(f"⚠️ Age/Gender detection disabled: {e}")

# ========== NEW ENDPOINT: Detect with Age/Gender ==========
@app.route('/detect_with_age', methods=['POST'])
def detect_with_age():
    """
    Detect cars, pedestrians, AND predict age/gender for each person
    Uses MiVOLO V2 for state-of-the-art age/gender estimation [citation:1]
    """
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        temp_path = TEMP_DIR / secure_filename(file.filename)
        file.save(str(temp_path))
        
        # Step 1: Run existing car/pedestrian detection
        detection_result = inference_engine.detect_image(temp_path)
        
        if not detection_result['success']:
            return jsonify(detection_result), 500
        
        # Use the resized image from the inference engine (matches bboxes)
        resized_img = detection_result.get('resized_image')
        if resized_img is None:
            # Fallback if resized_image is missing
            resized_img = cv2.imread(str(temp_path))
        
        # Step 2: Extract person bounding boxes
        person_bboxes = []
        for det in detection_result['detections']:
            if det['class'] == 'person':
                person_bboxes.append(det['bbox'])
        
        # Step 3: Run age/gender prediction if engine available
        age_gender_results = []
        if age_gender_engine and person_bboxes:
            age_gender_results = age_gender_engine.predict_multiple(resized_img, person_bboxes)
        
        # Step 4: Merge results
        final_detections = []
        person_idx = 0
        
        for det in detection_result['detections']:
            det_info = {
                'class': det['class'],
                'confidence': det['confidence'],
                'bbox': det['bbox']
            }
            
            if det['class'] == 'person' and person_idx < len(age_gender_results):
                ag = age_gender_results[person_idx]
                if ag:  # ag might be None if prediction failed for this specific person
                    det_info['age'] = ag['age']
                    det_info['gender'] = ag['gender']
                    det_info['gender_confidence'] = ag['gender_confidence']
                person_idx += 1
            
            final_detections.append(det_info)
        
        # Step 5: Announce results via server-side voice
        voice_announcer.announce(
            detection_result['stats']['cars'],
            detection_result['stats']['persons'],
            age_gender_results
        )
        
        # Cleanup
        if temp_path.exists():
            temp_path.unlink()
        
        # Don't send the numpy array in JSON
        if 'resized_image' in detection_result:
            del detection_result['resized_image']
        
        return jsonify({
            'success': True,
            'stats': detection_result['stats'],
            'detections': final_detections,
            'output_path': detection_result['output_path'],
            'age_gender_enabled': age_gender_engine is not None
        })
        
    except Exception as e:
        logger.error(f"Error in detect_with_age: {e}")
        return jsonify({'error': str(e)}), 500

# ========== NEW ENDPOINT: UTKFace Info (Optional) ==========
@app.route('/utkface/info', methods=['GET'])
def utkface_info():
    """Get information about UTKFace dataset"""
    from config import UTKFACE_PATH
    
    if not UTKFACE_PATH.exists():
        return jsonify({'available': False, 'path': str(UTKFACE_PATH)})
    
    # Count images (format: age_gender_race_timestamp.jpg)
    import re
    pattern = re.compile(r'^\d+_\d+_\d+_\d+\.jpg$')
    images = [f for f in UTKFACE_PATH.glob('*.jpg') if pattern.match(f.name)]
    
    return jsonify({
        'available': True,
        'path': str(UTKFACE_PATH),
        'image_count': len(images),
        'format': 'age_gender_race_timestamp.jpg'
    })

if __name__ == '__main__':
    app.run(host=FLASK_HOST, port=FLASK_PORT, debug=DEBUG, threaded=True)


