# 🛡️ IntelliCrime – Real-Time AI Crime Detection System

> AI-Powered Crime & Suspicious Activity Detection using USB Cameras, YOLOv8, Django, and Tailwind CSS.

![Python](https://img.shields.io/badge/Python-3.10+-blue) ![Django](https://img.shields.io/badge/Django-4.2-green) ![YOLOv8](https://img.shields.io/badge/YOLOv8-Ultralytics-purple) ![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 📌 Overview

IntelliCrime is a full-stack AI-powered crime detection web application. Plug in any USB camera, start the server, and get real-time AI-based detection of weapons, suspicious activity, theft, loitering, and after-hours intrusion.

### Key Features

- 🎥 **USB Plug-and-Play** – Works with any USB webcam (no IP config needed)
- 🧠 **YOLOv8 AI Detection** – Knife, gun, person, bag, vehicle detection
- 🔴 **Real-Time Alerts** – Flashing banners, sound alarms, database logging
- 📸 **Automatic Evidence** – Saves snapshots and 10-second video clips
- 📊 **Analytics Dashboard** – Charts, metrics, precision/recall tracking
- 🔐 **Authentication** – Role-based access (Admin, Officer, Viewer)
- 🎨 **Modern UI** – Dark theme, glassmorphism, smooth animations

---

## 📁 Project Structure

```
intelli_crime/
├── manage.py
├── requirements.txt
├── intelli_crime/           # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── crime_core/              # AI detection modules
│   ├── camera.py            # USB camera manager (OpenCV)
│   ├── detector.py          # YOLOv8 object detection
│   ├── tracker.py           # Object tracking across frames
│   ├── activity.py          # Crime logic (loitering, theft, etc.)
│   ├── recorder.py          # Evidence recording (images/video)
│   └── alerts.py            # Alert management system
├── dashboard/               # Django app
│   ├── models.py            # Camera, Incident, UserProfile models
│   ├── views.py             # Dashboard views + MJPEG streaming
│   ├── api_views.py         # REST API endpoints
│   ├── auth_views.py        # Login/Register
│   ├── urls.py / api_urls.py / auth_urls.py
│   ├── admin.py
│   └── management/commands/ # Setup command
├── templates/
│   ├── base.html            # Base layout with nav + alerts
│   ├── auth/login.html      # Login page
│   ├── auth/register.html   # Registration page
│   └── dashboard/
│       ├── index.html       # Main dashboard
│       ├── incidents.html   # Incident history table
│       └── analytics.html   # Charts & metrics
├── static/css/main.css
└── media/evidence/          # Auto-saved evidence
    ├── images/
    └── videos/
```

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **pip** (Python package manager)
- **USB Camera** (built-in laptop cam or external webcam)

### 1. Install Dependencies

```bash
cd intelli_crime
pip install -r requirements.txt
```

### 2. Initialize Database

```bash
python manage.py makemigrations dashboard
python manage.py migrate
```

### 3. Setup Default Users & Data

```bash
# Basic setup (creates admin + officer accounts)
python manage.py setup_intellicrime

# With demo data (sample incidents for testing)
python manage.py setup_intellicrime --demo
```

### 4. Run the Server

```bash
python manage.py runserver
```

### 5. Open Dashboard

- **URL:** http://127.0.0.1:8000/
- **Admin Login:** `admin` / `admin1234`
- **Officer Login:** `officer` / `officer1234`

### 6. Start Detection

1. Plug in your USB camera
2. Click **▶ Start** on the dashboard
3. AI detection begins automatically
4. Alerts appear when crime is detected

---

## 🧠 Detection Capabilities

| Detection | Alert Level | Trigger |
|-----------|-------------|---------|
| 🔴 Knife/Weapon | Critical | Object detected in frame |
| 🔴 Gun | Critical | Object detected in frame |
| 🟡 Theft | High | Object disappears near person |
| 🟠 Loitering | Medium | Person stationary > 20 seconds |
| 🟠 Running | Medium | High-speed movement detected |
| 🟠 After-Hours | High | Activity during restricted hours |
| 🟡 Suspicious Object | Medium | Unattended bag/suitcase |
| 🔵 Vehicle | Low | Vehicle in monitored zone |

---

## 🔌 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/incidents/` | GET | Latest incidents |
| `/api/alerts/` | GET | Active alerts |
| `/api/alerts/<id>/acknowledge/` | POST | Acknowledge alert |
| `/api/camera/status/` | GET | Camera status + FPS |
| `/api/camera/available/` | GET | List USB cameras |
| `/api/stats/` | GET | Dashboard statistics |
| `/api/metrics/` | GET | Detection performance |

---

## ⚙️ Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DJANGO_SECRET_KEY` | (dev key) | Django secret key |
| `DJANGO_DEBUG` | `True` | Debug mode |
| `DJANGO_ALLOWED_HOSTS` | `*` | Allowed hosts |
| `YOLO_MODEL_PATH` | `yolov8n.pt` | Path to YOLO model |

### Settings (`intelli_crime/settings.py`)

```python
DETECTION_CONFIDENCE_THRESHOLD = 0.50  # Min confidence (0.5+)
FRAME_RESIZE_WIDTH = 640               # Frame width
FRAME_RESIZE_HEIGHT = 480              # Frame height
PROCESS_EVERY_N_FRAMES = 2            # Skip frames
LOITERING_THRESHOLD_SECONDS = 20       # Loitering time
EVIDENCE_CLIP_DURATION = 10            # Video clip seconds
```

---

## 🧪 Testing

### Test with Laptop Camera

```bash
python manage.py runserver
# Open dashboard → Click Start → AI runs on webcam
```

### Test with External USB Camera

1. Plug in USB camera
2. Check available cameras at `/api/camera/available/`
3. Select device index and start

### Simulate Detection

Place a knife or scissors image in front of the camera to trigger weapon detection alerts.

---

## 📊 Research Metrics

The system tracks:

- **Precision** = TP / (TP + FP)
- **Recall** = TP / (TP + FN)
- **F1 Score** = 2 × (P × R) / (P + R)
- **Detection Latency** (milliseconds)
- **FPS** (frames per second)

View on the **Analytics** page.

---

## 🛡️ Security

- ✅ CSRF protection enabled
- ✅ `@login_required` on all views
- ✅ Role-based access control
- ✅ Secure media file access
- ✅ File upload size limits (10MB)
- ✅ Secret key via environment variable

---

## 🚀 Deployment (Linux/Production)

### 1. Install System Dependencies

```bash
sudo apt update
sudo apt install python3-pip python3-venv libgl1-mesa-glx
```

### 2. Setup Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn
```

### 3. Configure Environment

```bash
export DJANGO_SECRET_KEY='your-production-secret-key'
export DJANGO_DEBUG='False'
export DJANGO_ALLOWED_HOSTS='your-domain.com'
```

### 4. Collect Static Files

```bash
python manage.py collectstatic --noinput
```

### 5. Run with Gunicorn

```bash
gunicorn intelli_crime.wsgi:application --bind 0.0.0.0:8000 --workers 2
```

### 6. Nginx Configuration (Optional)

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location /static/ {
        alias /path/to/intelli_crime/staticfiles/;
    }

    location /media/ {
        alias /path/to/intelli_crime/media/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## 🏗️ Architecture

```
USB Camera → OpenCV Capture → YOLOv8 Detection → Crime Logic Analysis
                                    ↓
                         Bounding Box Overlay
                                    ↓
                     MJPEG Stream → Browser Dashboard
                                    ↓
                    Alert System → Evidence Recorder → Database
                                    ↓
                         Real-Time JS Updates → Charts
```

---

## 📝 License

MIT License – Free to use for research, education, and commercial purposes.

---

## 🇧🇩 Built for Bangladesh Security Sector

IntelliCrime is designed to be deployed in security-sensitive environments across Bangladesh. The system is optimized for:

- University campuses
- Shopping malls
- Residential buildings
- Office complexes
- Public transportation hubs

---

**Built with ❤️ using Python, Django, YOLOv8, and Tailwind CSS**
