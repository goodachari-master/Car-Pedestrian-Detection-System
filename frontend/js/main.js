// Main application logic
let currentFile = null;
let currentFileType = null;
let ageGenderEnabled = true;  // Default enabled (MiVOLO V2)

// DOM elements
const uploadImageBtn = document.getElementById('uploadImageBtn');
const uploadVideoBtn = document.getElementById('uploadVideoBtn');
const fileInput = document.getElementById('fileInput');
const imagePreview = document.getElementById('imagePreview');
const videoPreview = document.getElementById('videoPreview');
const noPreview = document.getElementById('noPreview');
const filenameDiv = document.getElementById('filename');
const detectBtn = document.getElementById('detectBtn');
const carCount = document.getElementById('carCount');
const personCount = document.getElementById('personCount');
const totalCount = document.getElementById('totalCount');
const inferenceTime = document.getElementById('inferenceTime');
const detectionList = document.getElementById('detectionList');

// Age/Gender DOM elements
const ageGenderToggle = document.getElementById('ageGenderToggle');
const ageGenderSummary = document.getElementById('ageGenderSummary');
const avgAgeSpan = document.getElementById('avgAge');
const genderSplitSpan = document.getElementById('genderSplit');
const ageRangeSpan = document.getElementById('ageRange');
const mivoloStatusSpan = document.getElementById('mivoloStatus');

// API endpoints
if (typeof API_BASE === 'undefined') {
    var API_BASE = ''; 
}

// ========== AGE/GENDER TOGGLE HANDLING ==========
const savedAgeGenderPref = localStorage.getItem('ageGenderEnabled');
if (savedAgeGenderPref !== null) {
    ageGenderEnabled = savedAgeGenderPref === 'true';
}
if (ageGenderToggle) {
    ageGenderToggle.checked = ageGenderEnabled;
    ageGenderToggle.addEventListener('change', (e) => {
        ageGenderEnabled = !!e.target.checked;
        localStorage.setItem('ageGenderEnabled', String(ageGenderEnabled));

        // Hide summary immediately when disabling
        if (!ageGenderEnabled && ageGenderSummary) {
            ageGenderSummary.style.display = 'none';
        }

        // Re-run detection if a file is already selected
        if (currentFile) {
            detectFile();
        }
    });
}

// ========== CHECK MiVOLO STATUS ON LOAD ==========
async function checkMiVOLOStatus() {
    if (!mivoloStatusSpan) return;

    try {
        // This endpoint existing implies the backend supports the optional age/gender module.
        const response = await fetch(`${API_BASE}/utkface/info`);
        if (response.ok) {
            mivoloStatusSpan.textContent = '✓ MiVOLO V2 Ready';
            mivoloStatusSpan.className = 'mivolo-status ready';
        } else {
            mivoloStatusSpan.textContent = '⚠️ Age/Gender Not Available';
            mivoloStatusSpan.className = 'mivolo-status not-ready';
        }
    } catch (error) {
        mivoloStatusSpan.textContent = '⚠️ Backend Not Connected';
        mivoloStatusSpan.className = 'mivolo-status not-ready';
    }
}

// Upload handlers
uploadImageBtn.addEventListener('click', () => {
    currentFileType = 'image';
    fileInput.accept = 'image/jpeg,image/png';
    fileInput.click();
});

uploadVideoBtn.addEventListener('click', () => {
    currentFileType = 'video';
    fileInput.accept = 'video/mp4,video/avi,video/mov';
    fileInput.click();
});

fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (!file) return;
    
    currentFile = file;
    filenameDiv.textContent = `Selected: ${file.name}`;
    
    // Preview
    const url = URL.createObjectURL(file);
    if (currentFileType === 'image') {
        imagePreview.style.display = 'block';
        videoPreview.style.display = 'none';
        noPreview.style.display = 'none';
        imagePreview.src = url;
    } else {
        imagePreview.style.display = 'none';
        videoPreview.style.display = 'block';
        noPreview.style.display = 'none';
        videoPreview.src = url;
    }
    
    // Auto-detect
    detectFile();
});

function isPersonClass(detClass) {
    const c = String(detClass || '').toLowerCase();
    return c === 'person' || c === 'pedestrian';
}

function updateAgeGenderUI(detections) {
    if (!ageGenderSummary || !avgAgeSpan || !genderSplitSpan || !ageRangeSpan) return;

    // Hide if feature disabled
    if (!ageGenderEnabled) {
        ageGenderSummary.style.display = 'none';
        return;
    }

    const persons = (detections || []).filter(d => isPersonClass(d.class) && typeof d.age !== 'undefined');
    if (persons.length === 0) {
        ageGenderSummary.style.display = 'none';
        return;
    }

    const ages = persons
        .map(p => Number(p.age))
        .filter(a => Number.isFinite(a));

    if (ages.length === 0) {
        ageGenderSummary.style.display = 'none';
        return;
    }

    const avg = ages.reduce((a, b) => a + b, 0) / ages.length;
    const min = Math.min(...ages);
    const max = Math.max(...ages);

    let male = 0;
    let female = 0;
    persons.forEach(p => {
        const g = String(p.gender || '').toLowerCase();
        if (g.startsWith('m')) male += 1;
        else if (g.startsWith('f')) female += 1;
    });

    avgAgeSpan.textContent = `${avg.toFixed(1)} years`;
    ageRangeSpan.textContent = `${min.toFixed(0)} - ${max.toFixed(0)} years`;
    if (male + female > 0) {
        genderSplitSpan.textContent = `Male: ${male} | Female: ${female}`;
    } else {
        genderSplitSpan.textContent = '-';
    }

    ageGenderSummary.style.display = 'block';
}

async function detectFile() {
    if (!currentFile) return;
    
    // Stop system status updates during detection to reduce server load
    if (statusInterval) clearInterval(statusInterval);
    
    const formData = new FormData();
    formData.append('file', currentFile);

    // MiVOLO age/gender endpoint currently supports images only.
    const endpoint =
        (ageGenderEnabled && currentFileType === 'image')
            ? '/detect_with_age'
            : '/detect';
    
    const startTime = performance.now();
    
    try {
        console.log(`🚀 Starting detection for: ${currentFile.name}...`);

        if (typeof showLoading === 'function') showLoading();
        
        // 🔊 Immediate voice feedback
        if (typeof speakMessage === 'function') {
            const typeMsg = currentFileType === 'video' ? 'video' : 'image';
            const agMsg = (endpoint === '/detect_with_age') ? ' with age and gender estimation' : '';
            speakMessage(`Processing ${typeMsg}${agMsg}. Please wait a moment.`);
        }
        
        const response = await fetch(`${API_BASE}${endpoint}`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`Server responded with ${response.status}`);
        }
        
        const result = await response.json();
        
        if (result.async && result.job_id) {
            // Handle background video job
            pollJobStatus(result.job_id, startTime);
        } else if (result.success) {
            handleDetectionResult(result, startTime);
            statusInterval = setInterval(updateSystemStatus, 5000);
        } else {
            alert('Detection failed: ' + (result.error || 'Unknown error'));
            statusInterval = setInterval(updateSystemStatus, 5000);
        }
    } catch (error) {
        console.error('Detection error:', error);
        alert('Failed to connect to backend. Make sure the server is running.');
        statusInterval = setInterval(updateSystemStatus, 5000);
    } finally {
        if (typeof hideLoading === 'function') hideLoading();
    }
}

async function pollJobStatus(jobId, startTime) {
    try {
        const response = await fetch(`${API_BASE}/job/${jobId}`);
        const job = await response.json();
        
        if (job.status === 'completed') {
            handleDetectionResult(job.result, startTime);
            statusInterval = setInterval(updateSystemStatus, 5000);
        } else if (job.status === 'failed') {
            alert('Video processing failed: ' + (job.error || 'Unknown error'));
            statusInterval = setInterval(updateSystemStatus, 5000);
        } else {
            // Still processing, update UI if needed
            if (job.progress) {
                console.log(`Processing: ${job.progress}%...`);
            }
            // Poll again in 2 seconds
            setTimeout(() => pollJobStatus(jobId, startTime), 2000);
        }
    } catch (error) {
        console.error('Polling error:', error);
        // Don't alert immediately on polling error, might be a temporary network hiccup
        setTimeout(() => pollJobStatus(jobId, startTime), 2000);
    }
}

function handleDetectionResult(result, startTime) {
    const endTime = performance.now();
    const timeMs = (endTime - startTime) / 1000;
    
    inferenceTime.textContent = timeMs.toFixed(2);
    
    if (result.stats) {
        if (typeof displayDetectionResults === 'function') {
            displayDetectionResults(result);
        } else {
            carCount.textContent = result.stats.cars;
            personCount.textContent = result.stats.persons;
            totalCount.textContent = result.stats.total;

            // Fallback rendering if display.js is unavailable
            detectionList.innerHTML = '';
            if (result.detections) {
                result.detections.forEach(det => {
                    const item = document.createElement('div');
                    item.className = 'detection-item';
                    const isCar = String(det.class).toLowerCase() === 'car';
                    const isPerson = isPersonClass(det.class);
                    const icon = isCar ? '🚗' : (isPerson ? '🚶' : '📦');

                    let extra = '';
                    if (isPerson && ageGenderEnabled && typeof det.age !== 'undefined') {
                        const age = Number(det.age);
                        const ageText = Number.isFinite(age) ? `${age.toFixed(0)}y` : String(det.age);
                        const genderText = det.gender ? String(det.gender) : '';
                        extra = ` | 🎂 ${ageText}${genderText ? ` | ${genderText}` : ''}`;
                    }

                    item.innerHTML = `${icon} ${String(det.class).toUpperCase()}: ${(det.confidence * 100).toFixed(1)}% confidence${extra} at position [${det.bbox.join(', ')}]`;
                    detectionList.appendChild(item);
                });
            }

            updateAgeGenderUI(result.detections || []);
        }

        // Ensure stale summary does not remain visible when age/gender data is absent
        if ((!result.detections || !result.detections.some(det => isPersonClass(det.class) && typeof det.age !== 'undefined')) && ageGenderSummary) {
            ageGenderSummary.style.display = 'none';
        }
    }
    
    // Update preview with detected image or video if available
    if (result.output_path) {
        const outputUrl = `${API_BASE}/output/${result.output_path}?t=${new Date().getTime()}`;
        if (currentFileType === 'image') {
            imagePreview.src = outputUrl;
        } else {
            videoPreview.src = outputUrl;
            videoPreview.load();
            videoPreview.play();
        }
    }

    // 🔊 Announce the results with a small delay to ensure browser readiness
    const hasAgeGenderData = !!(result.detections || []).some(
        det => isPersonClass(det.class) && typeof det.age !== 'undefined' && typeof det.gender !== 'undefined'
    );

    setTimeout(() => {
        if (ageGenderEnabled && hasAgeGenderData && typeof announceDetectionWithAge === 'function') {
            announceDetectionWithAge(result.detections || []);
        } else if (typeof announceDetection === 'function' && result.stats) {
            announceDetection(result.stats);
        }
    }, 500);
}

// System status monitoring
let statusInterval = null;

async function updateSystemStatus() {
    try {
        const response = await fetch(`${API_BASE}/system/status`);
        const status = await response.json();
        
        document.getElementById('cpuUsage').textContent = status.cpu_percent || 0;
        document.getElementById('ramUsage').textContent = (status.ram_used_gb || 0).toFixed(1);
    } catch (error) {
        console.error('Failed to get system status');
    }
}

// Update status every 5 seconds
statusInterval = setInterval(updateSystemStatus, 5000);
updateSystemStatus();

// Health check
async function healthCheck() {
    try {
        const response = await fetch(`${API_BASE}/health`);
        const data = await response.json();
        if (data.status === 'healthy') {
            document.getElementById('modelStatus').textContent = 'Pretrained Model Ready ✅';
        }
    } catch (error) {
        document.getElementById('modelStatus').textContent = 'Backend not connected ❌';
        console.error('Backend not reachable');
    }
}

healthCheck();
setInterval(healthCheck, 10000);

checkMiVOLOStatus();
