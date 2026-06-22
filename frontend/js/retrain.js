// Retraining functionality
const retrainModal = document.getElementById('retrainModal');
const closeBtn = document.querySelector('.close');
const trainingFiles = document.getElementById('trainingFiles');
const startTrainingBtn = document.getElementById('startTrainingBtn');
const cancelTrainingBtn = document.getElementById('cancelTrainingBtn');
const trainingProgress = document.getElementById('trainingProgress');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');

let selectedFiles = [];
let trainingInProgress = false;

// Open modal
retrainBtn.addEventListener('click', () => {
    retrainModal.style.display = 'flex';
});

// Close modal
closeBtn.addEventListener('click', () => {
    retrainModal.style.display = 'none';
});

window.addEventListener('click', (e) => {
    if (e.target === retrainModal) {
        retrainModal.style.display = 'none';
    }
});

// Handle training file selection
trainingFiles.addEventListener('change', (e) => {
    selectedFiles = Array.from(e.target.files);
    const imageList = document.getElementById('imageList');
    imageList.innerHTML = `<p>Selected ${selectedFiles.length} images</p>`;
});

// Start training
startTrainingBtn.addEventListener('click', async () => {
    if (selectedFiles.length < 50) {
        alert(`Need at least 50 images. You selected ${selectedFiles.length}`);
        return;
    }
    
    const epochs = document.getElementById('epochs').value;
    const batchSize = document.getElementById('batchSize').value;
    
    // Prepare data
    const formData = new FormData();
    selectedFiles.forEach(file => {
        formData.append('files', file);
    });
    formData.append('annotations', JSON.stringify([])); // Would include annotations
    
    trainingProgress.style.display = 'block';
    startTrainingBtn.disabled = true;
    trainingInProgress = true;
    
    try {
        // Prepare dataset
        const prepareResponse = await fetch(`${API_BASE}/retrain/prepare`, {
            method: 'POST',
            body: formData
        });
        
        const prepareResult = await prepareResponse.json();
        
        if (!prepareResult.success) {
            throw new Error(prepareResult.error);
        }
        
        // Start training
        const trainResponse = await fetch(`${API_BASE}/retrain/start`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ epochs: parseInt(epochs), batch_size: parseInt(batchSize) })
        });
        
        const trainResult = await trainResponse.json();
        
        if (trainResult.success) {
            progressText.textContent = 'Training completed successfully!';
            progressFill.style.width = '100%';
            setTimeout(() => {
                retrainModal.style.display = 'none';
                alert('Model retrained successfully! Switch to retrained model in dropdown.');
                document.getElementById('modelSelect').options[1].disabled = false;
            }, 2000);
        } else {
            throw new Error(trainResult.error);
        }
    } catch (error) {
        alert('Training failed: ' + error.message);
        progressText.textContent = 'Training failed';
    } finally {
        trainingInProgress = false;
        startTrainingBtn.disabled = false;
    }
});

// Cancel training
cancelTrainingBtn.addEventListener('click', async () => {
    if (trainingInProgress) {
        await fetch(`${API_BASE}/retrain/cancel`, { method: 'POST' });
        progressText.textContent = 'Training cancelled';
        trainingProgress.style.display = 'none';
        trainingInProgress = false;
        startTrainingBtn.disabled = false;
    }
});

// Check training status periodically
setInterval(async () => {
    if (trainingInProgress) {
        const response = await fetch(`${API_BASE}/retrain/status`);
        const status = await response.json();
        
        if (status.in_progress) {
            const percent = (status.current_epoch / status.total_epochs) * 100;
            progressFill.style.width = `${percent}%`;
            progressText.textContent = `Training epoch ${status.current_epoch}/${status.total_epochs} - Loss: ${status.current_loss.toFixed(4)}`;
        }
    }
}, 1000);