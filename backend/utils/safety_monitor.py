import psutil
import logging
import time
from threading import Thread, Event

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SafetyMonitor:
    """Monitors system resources to prevent laptop damage"""
    
    def __init__(self, max_cpu_percent=75, max_ram_gb=3.5):
        self.max_cpu_percent = max_cpu_percent
        self.max_ram_gb = max_ram_gb
        self.monitoring = False
        self.monitor_thread = None
        self.stop_event = Event()
    
    def start_monitoring(self):
        """Start background monitoring"""
        if self.monitoring:
            return
        
        self.monitoring = True
        self.stop_event.clear()
        self.monitor_thread = Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        logger.info("✅ Safety monitor started")
    
    def stop_monitoring(self):
        """Stop background monitoring"""
        self.monitoring = False
        self.stop_event.set()
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2)
        logger.info("Safety monitor stopped")
    
    def _monitor_loop(self):
        """Monitor resources in background"""
        while not self.stop_event.is_set():
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            ram_used_gb = memory.used / (1024**3)
            
            # Check CPU
            if cpu_percent > self.max_cpu_percent:
                logger.warning(f"⚠️ High CPU usage: {cpu_percent}% > {self.max_cpu_percent}%")
            
            # Check RAM
            if ram_used_gb > self.max_ram_gb:
                logger.warning(f"⚠️ High RAM usage: {ram_used_gb:.1f}GB > {self.max_ram_gb}GB")
            
            # Log current status every 30 seconds
            if int(time.time()) % 30 == 0:
                logger.debug(f"💻 CPU: {cpu_percent}% | RAM: {ram_used_gb:.1f}GB")
            
            time.sleep(5)
    
    def check_resources_before_inference(self):
        """Check if system has resources for inference"""
        cpu_percent = psutil.cpu_percent(interval=0.5)
        memory = psutil.virtual_memory()
        ram_used_gb = memory.used / (1024**3)
        
        if cpu_percent > self.max_cpu_percent:
            return False, f"CPU too high: {cpu_percent}%"
        if ram_used_gb > self.max_ram_gb:
            return False, f"RAM too high: {ram_used_gb:.1f}GB"
        
        return True, "Resources OK"
    
    def get_system_status(self):
        """Return current system status"""
        return {
            'cpu_percent': psutil.cpu_percent(interval=0.5),
            'ram_used_gb': psutil.virtual_memory().used / (1024**3),
            'ram_total_gb': psutil.virtual_memory().total / (1024**3),
            'disk_free_gb': psutil.disk_usage('/').free / (1024**3)
        }