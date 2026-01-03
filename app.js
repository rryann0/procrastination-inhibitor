class ProcrastinationInhibitor {
    constructor() {
        this.model = null;
        this.video = document.getElementById('video');
        this.canvas = document.getElementById('canvas');
        this.ctx = this.canvas.getContext('2d');
        this.isRunning = false;
        this.phoneDetectedStartTime = null;
        this.phoneDetected = false;
        this.alarmActive = false;
        this.alarmInterval = null;
        this.audioContext = null;
        
        this.confidenceThreshold = 0.2;
        this.alarmDuration = 0.5;
        this.alarmBeepInterval = 0.1;
        
        this.statusIndicator = document.getElementById('statusIndicator');
        this.statusText = document.getElementById('statusText');
        this.countdownContainer = document.getElementById('countdownContainer');
        this.countdownText = document.getElementById('countdownText');
        this.progressFill = document.getElementById('progressFill');
        this.alarmIndicator = document.getElementById('alarmIndicator');
        this.startBtn = document.getElementById('startBtn');
        this.stopBtn = document.getElementById('stopBtn');
        this.confidenceSlider = document.getElementById('confidenceSlider');
        this.confidenceValue = document.getElementById('confidenceValue');
        this.durationSlider = document.getElementById('durationSlider');
        this.durationValue = document.getElementById('durationValue');
        
        this.setupEventListeners();
        this.initializeAudio();
    }
    
    setupEventListeners() {
        this.startBtn.addEventListener('click', () => this.start());
        this.stopBtn.addEventListener('click', () => this.stop());
        
        this.confidenceSlider.addEventListener('input', (e) => {
            this.confidenceThreshold = parseFloat(e.target.value);
            this.confidenceValue.textContent = this.confidenceThreshold.toFixed(1);
        });
        
        this.durationSlider.addEventListener('input', (e) => {
            this.alarmDuration = parseFloat(e.target.value);
            this.durationValue.textContent = this.alarmDuration.toFixed(1);
        });
    }
    
    async initializeAudio() {
        try {
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
        } catch (e) {
            console.warn('Web Audio API not supported:', e);
        }
    }
    
    playBeep() {
        if (!this.audioContext) return;
        
        const oscillator = this.audioContext.createOscillator();
        const gainNode = this.audioContext.createGain();
        
        oscillator.connect(gainNode);
        gainNode.connect(this.audioContext.destination);
        
        oscillator.frequency.value = 800;
        oscillator.type = 'sine';
        
        gainNode.gain.setValueAtTime(0.3, this.audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.2);
        
        oscillator.start(this.audioContext.currentTime);
        oscillator.stop(this.audioContext.currentTime + 0.2);
    }
    
    startAlarm() {
        if (this.alarmActive) return;
        
        this.alarmActive = true;
        this.alarmIndicator.style.display = 'block';
        
        // Play beep immediately
        this.playBeep();
        
        // Continue beeping at interval
        this.alarmInterval = setInterval(() => {
            this.playBeep();
        }, this.alarmBeepInterval * 1000);
    }
    
    stopAlarm() {
        if (!this.alarmActive) return;
        
        this.alarmActive = false;
        this.alarmIndicator.style.display = 'none';
        
        if (this.alarmInterval) {
            clearInterval(this.alarmInterval);
            this.alarmInterval = null;
        }
    }
    
    async loadModel() {
        try {
            this.statusText.textContent = 'Loading AI model...';
            this.model = await cocoSsd.load();
            this.statusText.textContent = 'Model loaded!';
            return true;
        } catch (error) {
            console.error('Error loading model:', error);
            this.statusText.textContent = 'Error loading model';
            return false;
        }
    }
    
    async startCamera() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({
                video: { 
                    facingMode: 'user',
                    width: { ideal: 1280 },
                    height: { ideal: 720 }
                }
            });
            this.video.srcObject = stream;
            
            // Wait for video to be ready
            await new Promise((resolve) => {
                this.video.onloadedmetadata = () => {
                    this.canvas.width = this.video.videoWidth;
                    this.canvas.height = this.video.videoHeight;
                    resolve();
                };
            });
            
            return true;
        } catch (error) {
            console.error('Error accessing camera:', error);
            this.statusText.textContent = 'Camera access denied';
            alert('Please allow camera access to use this app.');
            return false;
        }
    }
    
    async start() {
        if (this.isRunning) return;
        
        // Load model if not loaded
        if (!this.model) {
            const loaded = await this.loadModel();
            if (!loaded) return;
        }
        
        // Start camera
        const cameraStarted = await this.startCamera();
        if (!cameraStarted) return;
        
        this.isRunning = true;
        this.startBtn.disabled = true;
        this.stopBtn.disabled = false;
        this.statusText.textContent = 'ALL CLEAR';
        this.statusIndicator.className = 'status-indicator all-clear';
        
        // Start detection loop
        this.detectLoop();
    }
    
    stop() {
        this.isRunning = false;
        this.startBtn.disabled = false;
        this.stopBtn.disabled = true;
        
        // Stop camera
        if (this.video.srcObject) {
            this.video.srcObject.getTracks().forEach(track => track.stop());
            this.video.srcObject = null;
        }
        
        // Stop alarm
        this.stopAlarm();
        this.phoneDetectedStartTime = null;
        this.phoneDetected = false;
        
        // Clear canvas
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        this.statusText.textContent = 'Stopped';
        this.statusIndicator.className = 'status-indicator';
        this.countdownContainer.style.display = 'none';
    }
    
    async detectLoop() {
        if (!this.isRunning) return;
        
        const predictions = await this.model.detect(this.video);
        this.drawDetections(predictions);
        this.updateStatus(predictions);
        
        // Continue loop
        requestAnimationFrame(() => this.detectLoop());
    }
    
    drawDetections(predictions) {
        // Clear canvas
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        // Draw detections
        predictions.forEach(prediction => {
            if (prediction.class === 'cell phone' && prediction.score >= this.confidenceThreshold) {
                const [x, y, width, height] = prediction.bbox;
                
                // Draw bounding box
                this.ctx.strokeStyle = '#ff0000';
                this.ctx.lineWidth = 3;
                this.ctx.strokeRect(x, y, width, height);
                
                // Draw corner markers
                const cornerLength = 20;
                this.ctx.beginPath();
                // Top-left
                this.ctx.moveTo(x, y);
                this.ctx.lineTo(x + cornerLength, y);
                this.ctx.moveTo(x, y);
                this.ctx.lineTo(x, y + cornerLength);
                // Top-right
                this.ctx.moveTo(x + width, y);
                this.ctx.lineTo(x + width - cornerLength, y);
                this.ctx.moveTo(x + width, y);
                this.ctx.lineTo(x + width, y + cornerLength);
                // Bottom-left
                this.ctx.moveTo(x, y + height);
                this.ctx.lineTo(x + cornerLength, y + height);
                this.ctx.moveTo(x, y + height);
                this.ctx.lineTo(x, y + height - cornerLength);
                // Bottom-right
                this.ctx.moveTo(x + width, y + height);
                this.ctx.lineTo(x + width - cornerLength, y + height);
                this.ctx.moveTo(x + width, y + height);
                this.ctx.lineTo(x + width, y + height - cornerLength);
                this.ctx.stroke();
                
                // Draw label
                const label = `PHONE DETECTED ${Math.round(prediction.score * 100)}%`;
                this.ctx.fillStyle = 'rgba(255, 0, 0, 0.85)';
                this.ctx.fillRect(x, y - 25, width, 25);
                this.ctx.fillStyle = 'white';
                this.ctx.font = 'bold 14px sans-serif';
                this.ctx.fillText(label, x + 5, y - 8);
            }
        });
    }
    
    updateStatus(predictions) {
        const phoneDetected = predictions.some(
            p => p.class === 'cell phone' && p.score >= this.confidenceThreshold
        );
        
        const currentTime = Date.now() / 1000;
        
        if (phoneDetected) {
            // Phone detected
            if (this.phoneDetectedStartTime === null) {
                this.phoneDetectedStartTime = currentTime;
            }
            
            this.statusText.textContent = 'PHONE DETECTED';
            this.statusIndicator.className = 'status-indicator phone-detected';
            
            const elapsed = currentTime - this.phoneDetectedStartTime;
            
            if (elapsed >= this.alarmDuration && !this.phoneDetected) {
                this.phoneDetected = true;
                this.startAlarm();
            }
            
            if (!this.alarmActive) {
                // Show countdown
                this.countdownContainer.style.display = 'block';
                const remaining = Math.max(0, this.alarmDuration - elapsed);
                this.countdownText.textContent = `Alarm in: ${remaining.toFixed(1)}s`;
                
                const progress = Math.min(1, elapsed / this.alarmDuration);
                this.progressFill.style.width = `${progress * 100}%`;
            } else {
                this.countdownContainer.style.display = 'none';
            }
        } else {
            // No phone detected
            if (this.phoneDetectedStartTime !== null) {
                this.phoneDetectedStartTime = null;
                this.phoneDetected = false;
                this.stopAlarm();
            }
            
            this.statusText.textContent = 'ALL CLEAR';
            this.statusIndicator.className = 'status-indicator all-clear';
            this.countdownContainer.style.display = 'none';
        }
    }
}

// Initialize app when page loads
window.addEventListener('DOMContentLoaded', () => {
    new ProcrastinationInhibitor();
});

