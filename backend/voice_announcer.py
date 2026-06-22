import pyttsx3
import threading
import logging
from pathlib import Path
import tempfile
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VoiceAnnouncer:
    """Handles text-to-speech announcements"""
    
    def __init__(self):
        self.engine = None
        self.is_speaking = False
        self.init_engine()
    
    def init_engine(self):
        """Initialize TTS engine"""
        try:
            # Try pyttsx3 first (offline, works without internet)
            import pyttsx3
            self.engine = pyttsx3.init()
            
            # Configure voice
            self.engine.setProperty('rate', 150)    # Speed (words per minute)
            self.engine.setProperty('volume', 0.9)  # Volume (0-1)
            
            # Get available voices
            voices = self.engine.getProperty('voices')
            
            # Try to select a female voice if available
            for voice in voices:
                if 'female' in voice.name.lower() or 'samantha' in voice.name.lower():
                    self.engine.setProperty('voice', voice.id)
                    break
            
            logger.info("✅ TTS engine initialized (pyttsx3)")
            self.engine_type = "pyttsx3"
            
        except ImportError:
            # Fallback to gTTS (requires internet)
            try:
                from gtts import gTTS
                self.gtts = gTTS
                logger.info("✅ TTS engine initialized (gTTS - requires internet)")
                self.engine_type = "gtts"
            except ImportError:
                logger.error("No TTS engine available. Install pyttsx3 or gtts")
                self.engine_type = None
    
    def format_message(self, cars, persons, age_gender_data=None):
        """Format detection results into natural speech"""
        if cars == 0 and persons == 0:
            return "No cars and no pedestrians detected."
        
        parts = []
        
        # Cars
        if cars == 1:
            parts.append("1 car")
        elif cars > 1:
            parts.append(f"{cars} cars")
        
        # Pedestrians
        if persons == 1:
            parts.append("1 pedestrian")
        elif persons > 1:
            parts.append(f"{persons} pedestrians")
        
        message = " and ".join(parts) + " detected."
        
        # Add age/gender details if available
        if age_gender_data and len(age_gender_data) > 0:
            # Filter for persons with age/gender info
            valid_ag = [ag for ag in age_gender_data if ag and 'age' in ag]
            
            if len(valid_ag) == 1:
                ag = valid_ag[0]
                message += f" Age approximately {int(ag['age'])} years, {ag['gender']}."
            elif len(valid_ag) > 1:
                avg_age = sum(ag['age'] for ag in valid_ag) / len(valid_ag)
                males = sum(1 for ag in valid_ag if ag['gender'] == 'male')
                females = sum(1 for ag in valid_ag if ag['gender'] == 'female')
                
                message += f" Average age is {int(avg_age)}."
                if males > 0 and females > 0:
                    message += f" Found {males} male{'s' if males != 1 else ''} and {females} female{'s' if females != 1 else ''}."
                elif males > 0:
                    message += f" All {males} are male." if males > 1 else "The person is male."
                elif females > 0:
                    message += f" All {females} are female." if females > 1 else "The person is female."
        
        return message

    def announce(self, cars, persons, age_gender_data=None, async_mode=True):
        """Announce detection results"""
        message = self.format_message(cars, persons, age_gender_data)
        
        if self.engine_type is None:
            logger.warning(f"No TTS engine: {message}")
            return
        
        def speak():
            try:
                if self.engine_type == "pyttsx3":
                    self.engine.say(message)
                    self.engine.runAndWait()
                elif self.engine_type == "gtts":
                    # Save to temporary file and play
                    tts = self.gtts(text=message, lang='en', slow=False)
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as fp:
                        temp_path = fp.name
                    tts.save(temp_path)
                    
                    # Play audio
                    import playsound
                    playsound.playsound(temp_path)
                    
                    # Cleanup
                    os.unlink(temp_path)
                
                logger.info(f"🔊 Announced: {message}")
                
            except Exception as e:
                logger.error(f"TTS failed: {e}")
        
        if async_mode:
            thread = threading.Thread(target=speak, daemon=True)
            thread.start()
        else:
            speak()
    
    def announce_custom(self, message):
        """Announce custom message"""
        if self.engine_type is None:
            return
        
        def speak():
            try:
                if self.engine_type == "pyttsx3":
                    self.engine.say(message)
                    self.engine.runAndWait()
                elif self.engine_type == "gtts":
                    tts = self.gtts(text=message, lang='en', slow=False)
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as fp:
                        temp_path = fp.name
                    tts.save(temp_path)
                    import playsound
                    playsound.playsound(temp_path)
                    os.unlink(temp_path)
            except Exception as e:
                logger.error(f"TTS failed: {e}")
        
        thread = threading.Thread(target=speak, daemon=True)
        thread.start()

# Create global instance
voice_announcer = VoiceAnnouncer()