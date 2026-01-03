# Procrastination Inhibitor
App that finds phones using webcam and plays an alarm when phone is detected for too long. Available in two versions: browser-based app (TensorFlow/COCO-SSD) and desktop app (YOLOv8).

**Requirements:** Python 3.8+, webcam, packages from requirements.txt

## Installation (Browser)
1. Start web server by running:
```bash
python server.py
```
2. App will open in your browser at `http://localhost:8000`
3. Click "Start Detection" and allow camera access

### Customization
Use the built-in sliders to adjust confidence (higher confidence = less sensitive), duration, and interval

## Installation (Desktop)
1. Clone or download this repo
2. Install dependencies:
```bash
pip install -r requirements.txt
```
3. Run the script:
```bash
python procrastination_inhibitor.py
```

### Customization
`--confidence` (range: 0.0 - 1.0, default: 0.2): Confidence threshold for detection

`--duration` (default: 0.5): Seconds of detection before alarm triggers

`--interval` (default: 0.1): Seconds between alarm beeps