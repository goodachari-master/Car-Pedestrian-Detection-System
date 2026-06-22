// ========== DISPLAY.JS - UPDATED WITH AGE/GENDER ==========

let lastDetectionStats = null;
let lastDetections = [];

function displayDetectionResults(result) {
    lastDetectionStats = result.stats;
    lastDetections = result.detections || [];
    
    // Update statistics
    document.getElementById('carCount').textContent = result.stats.cars;
    document.getElementById('personCount').textContent = result.stats.persons;
    document.getElementById('totalCount').textContent = result.stats.total;
    
    // Display image if available
    if (result.image_data) {
        const imgElement = document.getElementById('imagePreview');
        imgElement.src = `data:image/jpeg;base64,${result.image_data}`;
        imgElement.style.display = 'block';
        document.getElementById('videoPreview').style.display = 'none';
        document.getElementById('noPreview').style.display = 'none';
    }
    
    // Display detection list with age/gender
    displayDetectionList(result.detections);
    
    // Display age/gender summary
    if (result.age_gender_enabled !== false && result.detections) {
        displayAgeGenderSummary(result.detections);
    }
}

function displayDetectionList(detections) {
    const detectionList = document.getElementById('detectionList');
    detectionList.innerHTML = '';
    
    if (!detections || detections.length === 0) {
        detectionList.innerHTML = '<p style="color: #999; text-align: center;">No cars or pedestrians detected</p>';
        return;
    }
    
    // Separate cars and persons for better organization
    const cars = detections.filter(d => d.class === 'car');
    const persons = detections.filter(d => d.class === 'person');
    
    // Display cars
    if (cars.length > 0) {
        const carHeader = document.createElement('div');
        carHeader.innerHTML = '<h4 style="margin: 10px 0 5px; color: #4caf50;">🚗 Vehicles</h4>';
        detectionList.appendChild(carHeader);
        
        cars.forEach((det, idx) => {
            const item = document.createElement('div');
            item.className = 'detection-item car';
            item.innerHTML = `
                <strong>${idx + 1}.</strong>
                <span style="color: #4caf50; font-weight: bold;">CAR</span>
                - Confidence: ${(det.confidence * 100).toFixed(1)}%
                <br>
                <small>Position: (${det.bbox[0]}, ${det.bbox[1]}) to (${det.bbox[2]}, ${det.bbox[3]})</small>
            `;
            detectionList.appendChild(item);
        });
    }
    
    // Display persons with age/gender
    if (persons.length > 0) {
        const personHeader = document.createElement('div');
        personHeader.innerHTML = '<h4 style="margin: 10px 0 5px; color: #f44336;">🚶 Pedestrians</h4>';
        detectionList.appendChild(personHeader);
        
        persons.forEach((det, idx) => {
            const item = document.createElement('div');
            item.className = 'detection-item person';
            
            let ageGenderHtml = '';
            if (det.age !== undefined && det.gender !== undefined) {
                const genderEmoji = det.gender === 'male' ? '👨' : (det.gender === 'female' ? '👩' : '👤');
                ageGenderHtml = `
                    <div style="margin-top: 5px;">
                        <span class="age-badge">🎂 Age: ${det.age} years</span>
                        <span class="age-badge" style="margin-left: 8px;">${genderEmoji} Gender: ${det.gender}</span>
                        <span class="age-badge" style="margin-left: 8px;">📊 ${(det.gender_confidence * 100).toFixed(1)}% conf</span>
                    </div>
                `;
            }
            
            item.innerHTML = `
                <strong>${idx + 1}.</strong>
                <span style="color: #f44336; font-weight: bold;">PERSON</span>
                - Confidence: ${(det.confidence * 100).toFixed(1)}%
                ${ageGenderHtml}
                <small>Position: (${det.bbox[0]}, ${det.bbox[1]}) to (${det.bbox[2]}, ${det.bbox[3]})</small>
            `;
            detectionList.appendChild(item);
        });
    }
}

function displayAgeGenderSummary(detections) {
    const persons = detections.filter(d => d.class === 'person' && d.age !== undefined);
    const summaryDiv = document.getElementById('ageGenderSummary');
    const avgAgeSpan = document.getElementById('avgAge');
    const genderSplitSpan = document.getElementById('genderSplit');
    const ageRangeSpan = document.getElementById('ageRange');
    
    if (persons.length === 0) {
        summaryDiv.style.display = 'none';
        return;
    }
    
    // Calculate statistics
    const ages = persons.map(p => p.age);
    const avgAge = ages.reduce((a, b) => a + b, 0) / ages.length;
    const minAge = Math.min(...ages);
    const maxAge = Math.max(...ages);
    
    const maleCount = persons.filter(p => p.gender === 'male').length;
    const femaleCount = persons.filter(p => p.gender === 'female').length;
    
    // Update summary display
    avgAgeSpan.textContent = `${avgAge.toFixed(1)} years`;
    genderSplitSpan.textContent = `👨 ${maleCount} / 👩 ${femaleCount}`;
    ageRangeSpan.textContent = `${minAge} - ${maxAge} years`;
    
    summaryDiv.style.display = 'block';
}

function showLoading() {
    const existing = document.getElementById('loadingIndicator');
    if (existing) existing.remove();

    const loadingDiv = document.createElement('div');
    loadingDiv.id = 'loadingIndicator';
    loadingDiv.innerHTML = '<div class="loading-spinner">⏳ Processing image...</div>';
    loadingDiv.style.cssText = 'text-align: center; padding: 20px; background: #f5f5f5; border-radius: 10px; margin: 10px 0;';
    document.querySelector('.results-section').prepend(loadingDiv);
}

function hideLoading() {
    const loadingDiv = document.getElementById('loadingIndicator');
    if (loadingDiv) loadingDiv.remove();
}

function showError(message) {
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-message';
    errorDiv.innerHTML = `
        <div style="background: #f44336; color: white; padding: 10px; border-radius: 5px; margin: 10px 0;">
            ⚠️ ${message}
        </div>
    `;
    document.querySelector('.results-section').prepend(errorDiv);
    setTimeout(() => errorDiv.remove(), 5000);
}
