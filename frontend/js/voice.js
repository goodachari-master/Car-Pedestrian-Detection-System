// ========== VOICE.JS - UPDATED WITH AGE/GENDER ANNOUNCEMENTS ==========

let voiceEnabled = true;
let lastAnnouncementMessage = "";

function loadVoicePreferences() {
    const saved = localStorage.getItem('voiceEnabled');
    if (saved !== null) voiceEnabled = saved === 'true';
    
    const voiceBtn = document.getElementById('voiceToggle');
    if (voiceBtn) {
        voiceBtn.textContent = voiceEnabled ? '🔊 Voice: ON' : '🔇 Voice: OFF';
        voiceBtn.classList.remove('on', 'off');
        voiceBtn.classList.add(voiceEnabled ? 'on' : 'off');
    }
}

function toggleVoice() {
    voiceEnabled = !voiceEnabled;
    localStorage.setItem('voiceEnabled', voiceEnabled);
    
    const voiceBtn = document.getElementById('voiceToggle');
    if (voiceBtn) {
        voiceBtn.textContent = voiceEnabled ? '🔊 Voice: ON' : '🔇 Voice: OFF';
        voiceBtn.classList.remove('on', 'off');
        voiceBtn.classList.add(voiceEnabled ? 'on' : 'off');
    }
    
    if (voiceEnabled) {
        speakMessage("Voice announcements enabled");
    }
}

function speakMessage(message) {
    if (!voiceEnabled) return;
    
    if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(message);
        
        const volume = parseFloat(localStorage.getItem('voiceVolume') || '100') / 100;
        const rate = parseFloat(localStorage.getItem('voiceRate') || '0.9');
        
        utterance.volume = volume;
        utterance.rate = rate;
        
        window.speechSynthesis.speak(utterance);
        console.log(`🔊 Speaking: "${message}"`);
    }
}

function announceDetection(stats) {
    const { cars, persons } = stats;
    let message = "";
    
    if (cars === 0 && persons === 0) {
        message = "No cars and no pedestrians detected in this image.";
    } else {
        const carText = cars === 0 ? "no cars" : (cars === 1 ? "1 car" : `${cars} cars`);
        const personText = persons === 0 ? "no pedestrians" : (persons === 1 ? "1 pedestrian" : `${persons} pedestrians`);
        message = `${carText} and ${personText} detected.`;
    }
    
    lastAnnouncementMessage = message;
    speakMessage(message);
}

// Announce detection with age/gender details
function announceDetectionWithAge(detections) {
    if (!voiceEnabled) return;
    
    const cars = detections.filter(d => d.class === 'car');
    const persons = detections.filter(d => d.class === 'person');
    
    let message = "";
    
    // Car count
    if (cars.length === 0) {
        message += "No cars";
    } else if (cars.length === 1) {
        message += "1 car";
    } else {
        message += `${cars.length} cars`;
    }
    
    // Person count with age/gender
    if (persons.length === 0) {
        message += " and no pedestrians detected.";
    } else if (persons.length === 1) {
        const p = persons[0];
        if (p.age !== undefined && p.gender !== undefined) {
            message += ` and 1 pedestrian detected. Age approximately ${p.age} years, ${p.gender}.`;
        } else {
            message += " and 1 pedestrian detected.";
        }
    } else {
        message += ` and ${persons.length} pedestrians detected.`;
        
        // Add age summary for multiple persons
        const validAges = persons.filter(p => p.age !== undefined).map(p => p.age);
        if (validAges.length > 0) {
            const avgAge = validAges.reduce((a, b) => a + b, 0) / validAges.length;
            message += ` Average age approximately ${Math.round(avgAge)} years.`;
        }
        
        // Gender distribution
        const males = persons.filter(p => p.gender === 'male').length;
        const females = persons.filter(p => p.gender === 'female').length;
        if (males > 0 || females > 0) {
            message += ` Gender distribution: ${males} male, ${females} female.`;
        }
    }
    
    lastAnnouncementMessage = message;
    speakMessage(message);
}

function repeatLastAnnouncement() {
    if (lastAnnouncementMessage) {
        speakMessage(lastAnnouncementMessage);
    } else {
        speakMessage("No previous detection to repeat. Please upload an image first.");
    }
}

function setVoiceVolume(value) {
    localStorage.setItem('voiceVolume', value);
}

function setVoiceRate(value) {
    localStorage.setItem('voiceRate', value);
}

// Volume/Rate slider listeners
document.addEventListener('DOMContentLoaded', () => {
    const volumeSlider = document.getElementById('voiceVolume');
    const rateSlider = document.getElementById('voiceRate');
    
    if (volumeSlider) {
        volumeSlider.value = localStorage.getItem('voiceVolume') || '100';
        volumeSlider.addEventListener('change', (e) => setVoiceVolume(e.target.value));
    }
    
    if (rateSlider) {
        rateSlider.value = localStorage.getItem('voiceRate') || '0.9';
        rateSlider.addEventListener('change', (e) => setVoiceRate(e.target.value));
    }
});

loadVoicePreferences();
