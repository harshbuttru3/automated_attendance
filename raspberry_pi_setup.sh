#!/bin/bash

# 🤖 Raspberry Pi Face Recognition Attendance System Setup
# This script installs the complete attendance system on Raspberry Pi

echo "🚀 Setting up Face Recognition Attendance System on Raspberry Pi..."
echo "=================================================="

# Check if running on Raspberry Pi
if ! grep -q "Raspberry Pi" /proc/cpuinfo; then
    echo "⚠️  Warning: This script is designed for Raspberry Pi"
    echo "   Running on other systems may cause issues"
    read -p "Continue anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Update system
echo "📦 Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install required packages
echo "📦 Installing required packages..."
sudo apt install -y python3 python3-pip python3-venv git curl wget

# Install OpenCV dependencies
echo "📦 Installing OpenCV dependencies..."
sudo apt install -y libopencv-dev python3-opencv
sudo apt install -y libatlas-base-dev libhdf5-dev libhdf5-serial-dev
sudo apt install -y libjasper-dev libqtcore4 libqtgui4 libqt4-test

# Install MySQL
echo "📦 Installing MySQL..."
sudo apt install -y mysql-server mysql-client

# Install Node.js
echo "📦 Installing Node.js..."
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs

# Create application directory
echo "📁 Creating application directory..."
sudo mkdir -p /opt/attendance-system
sudo chown $USER:$USER /opt/attendance-system
cd /opt/attendance-system

# Clone or copy your project files
echo "📥 Setting up project files..."
# Note: You'll need to copy your project files here
# For now, we'll create the structure

# Create directory structure
mkdir -p {face_recognition_api,backend,frontend,TrainingImage,StudentDetails,TrainingImageLabel,Attendance}

# Create Python virtual environment
echo "🐍 Setting up Python virtual environment..."
python3 -m venv face_recognition_env
source face_recognition_env/bin/activate

# Install Python dependencies
echo "📦 Installing Python dependencies..."
pip install --upgrade pip
pip install Flask==3.0.0 Flask-CORS==4.0.0 opencv-contrib-python==4.12.0.88
pip install Pillow==11.3.0 pandas==2.3.2 numpy==2.2.6 Werkzeug==3.1.3

# Install Node.js dependencies
echo "📦 Installing Node.js dependencies..."
cd backend
npm init -y
npm install express cors mysql2 bcryptjs jsonwebtoken dotenv axios nodemon

# Create systemd service for automated attendance
echo "🔧 Creating systemd service..."
sudo tee /etc/systemd/system/automated-attendance.service > /dev/null <<EOF
[Unit]
Description=Automated Face Recognition Attendance System
After=network.target mysql.service

[Service]
Type=simple
User=$USER
WorkingDirectory=/opt/attendance-system
ExecStart=/opt/attendance-system/face_recognition_env/bin/python automated_camera_service.py
Restart=always
RestartSec=10
Environment=PATH=/opt/attendance-system/face_recognition_env/bin

[Install]
WantedBy=multi-user.target
EOF

# Create automated camera service
echo "📷 Creating automated camera service..."
cat > automated_camera_service.py << 'EOF'
#!/usr/bin/env python3
"""
Automated Face Recognition Attendance Camera Service
Runs on Raspberry Pi to continuously monitor entrance
"""

import cv2
import time
import requests
import base64
import logging
from datetime import datetime
import os

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('automated_attendance.log'),
        logging.StreamHandler()
    ]
)

class AutomatedAttendanceCamera:
    def __init__(self, camera_index=0, api_url="http://localhost:5000", detection_interval=5000):
        self.camera_index = camera_index
        self.api_url = api_url
        self.detection_interval = detection_interval
        self.is_running = False
        self.camera = None
        
    def initialize_camera(self):
        """Initialize camera connection"""
        try:
            self.camera = cv2.VideoCapture(self.camera_index)
            if not self.camera.isOpened():
                logging.error("❌ Failed to open camera")
                return False
            
            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.camera.set(cv2.CAP_PROP_FPS, 15)
            
            logging.info("✅ Camera initialized successfully")
            return True
            
        except Exception as e:
            logging.error(f"❌ Error initializing camera: {e}")
            return False
    
    def capture_image(self):
        """Capture image from camera"""
        try:
            if self.camera is None or not self.camera.isOpened():
                if not self.initialize_camera():
                    return None
            
            ret, frame = self.camera.read()
            if not ret:
                logging.warning("⚠️ Failed to capture frame")
                return None
            
            # Resize frame for better performance
            frame = cv2.resize(frame, (640, 480))
            
            # Convert to JPEG
            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            return buffer.tobytes()
            
        except Exception as e:
            logging.error(f"❌ Error capturing image: {e}")
            return None
    
    def process_image(self, image):
        """Process image through face recognition API"""
        try:
            # Convert to base64
            image_base64 = base64.b64encode(image).decode('utf-8')
            
            # Send to API
            response = requests.post(
                f"{self.api_url}/api/automated-attendance/process",
                json={
                    'image': f"data:image/jpeg;base64,{image_base64}",
                    'timestamp': datetime.now().isoformat()
                },
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                logging.info(f"✅ Processed {len(data.get('attendance_records', []))} students")
            else:
                logging.warning(f"⚠️ API error: {response.status_code}")
                
        except Exception as e:
            logging.error(f"❌ Error processing image: {e}")
    
    def start_monitoring(self):
        """Start continuous monitoring"""
        self.is_running = True
        logging.info("🚀 Starting automated attendance monitoring...")
        
        # Initialize camera
        if not self.initialize_camera():
            logging.error("❌ Failed to initialize camera. Exiting.")
            return
        
        frame_count = 0
        while self.is_running:
            try:
                frame_count += 1
                logging.info(f"📸 Capturing frame {frame_count}")
                
                # Capture image
                image = self.capture_image()
                
                if image is not None:
                    # Process image
                    self.process_image(image)
                else:
                    logging.warning("⚠️ No image captured, retrying...")
                
                # Wait for next detection cycle
                time.sleep(self.detection_interval / 1000)
                
            except KeyboardInterrupt:
                logging.info("⏹️ Stopping monitoring...")
                break
            except Exception as e:
                logging.error(f"❌ Error in monitoring loop: {e}")
                time.sleep(5)  # Wait before retrying
        
        self.cleanup()
    
    def cleanup(self):
        """Clean up resources"""
        if self.camera:
            self.camera.release()
        logging.info("🧹 Camera resources cleaned up")
    
    def stop_monitoring(self):
        """Stop monitoring"""
        self.is_running = False
        logging.info("⏹️ Stopping automated attendance monitoring...")

def main():
    """Main function"""
    # Configuration
    CAMERA_INDEX = 0  # USB camera index
    API_URL = "http://localhost:5000"  # Local API
    DETECTION_INTERVAL = 5000  # 5 seconds
    
    # Create camera service
    camera = AutomatedAttendanceCamera(
        camera_index=CAMERA_INDEX,
        api_url=API_URL,
        detection_interval=DETECTION_INTERVAL
    )
    
    try:
        camera.start_monitoring()
    except KeyboardInterrupt:
        logging.info("🛑 Interrupted by user")
    finally:
        camera.cleanup()

if __name__ == "__main__":
    main()
EOF

# Make script executable
chmod +x automated_camera_service.py

# Create startup script
echo "🚀 Creating startup script..."
cat > start_system.sh << 'EOF'
#!/bin/bash

echo "🤖 Starting Face Recognition Attendance System..."

# Start MySQL if not running
sudo systemctl start mysql

# Start backend server
cd /opt/attendance-system/backend
npm start &

# Start face recognition API
cd /opt/attendance-system
source face_recognition_env/bin/activate
python face_recognition_api.py &

# Start automated camera service
python automated_camera_service.py &

echo "✅ All services started!"
echo "🌐 Backend: http://localhost:5000"
echo "🐍 Face Recognition API: http://localhost:5001"
echo "📷 Automated camera service: Running"

# Keep script running
wait
EOF

chmod +x start_system.sh

# Create configuration file
echo "⚙️ Creating configuration file..."
cat > config.py << 'EOF'
# Configuration for Raspberry Pi Attendance System

import os

# Camera Configuration
CAMERA_CONFIG = {
    'index': 0,  # USB camera index
    'width': 640,
    'height': 480,
    'fps': 15,
    'quality': 80
}

# API Configuration
API_CONFIG = {
    'backend_url': 'http://localhost:5000',
    'face_recognition_url': 'http://localhost:5001',
    'detection_interval_ms': 5000,
    'confidence_threshold': 60
}

# System Configuration
SYSTEM_CONFIG = {
    'auto_start': True,
    'log_level': 'INFO',
    'data_directory': '/opt/attendance-system',
    'backup_enabled': True
}

# Database Configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'attendance_user',
    'password': 'attendance123',
    'database': 'attendance_system'
}
EOF

# Create requirements file
echo "📋 Creating requirements file..."
cat > requirements.txt << 'EOF'
Flask==3.0.0
Flask-CORS==4.0.0
opencv-contrib-python==4.12.0.88
Pillow==11.3.0
pandas==2.3.2
numpy==2.2.6
Werkzeug==1.1.3
requests==2.31.0
mysql-connector-python==8.0.33
EOF

# Create README
echo "📖 Creating README..."
cat > README.md << 'EOF'
# 🤖 Raspberry Pi Face Recognition Attendance System

## 🚀 Quick Start

1. **Start the system:**
   ```bash
   ./start_system.sh
   ```

2. **Access admin panel:**
   - Open browser and go to: http://YOUR_PI_IP:5000
   - Login with admin credentials

3. **Start automated attendance:**
   - Go to "Automated Attendance Manager"
   - Click "Start Automated System"

## 📁 Directory Structure

```
/opt/attendance-system/
├── face_recognition_env/     # Python virtual environment
├── backend/                  # Node.js backend
├── frontend/                 # React frontend (optional)
├── TrainingImage/            # Student face images
├── StudentDetails/           # Student information
├── TrainingImageLabel/       # Trained models
├── Attendance/               # Attendance records
├── automated_camera_service.py  # Main camera service
├── start_system.sh           # Startup script
└── config.py                 # Configuration file
```

## 🔧 Configuration

Edit `config.py` to modify:
- Camera settings
- API endpoints
- Detection parameters
- Database connection

## 📊 Monitoring

- **Logs:** `automated_attendance.log`
- **System status:** `sudo systemctl status automated-attendance`
- **View logs:** `sudo journalctl -u automated-attendance -f`

## 🛠️ Troubleshooting

1. **Camera not working:**
   - Check USB connection
   - Verify camera permissions
   - Test with: `python3 -c "import cv2; print(cv2.__version__)"`

2. **API connection failed:**
   - Check if backend is running
   - Verify port 5000 is accessible
   - Check firewall settings

3. **Face recognition not working:**
   - Ensure students are registered
   - Check model is trained
   - Verify image quality

## 📞 Support

For issues, check:
1. System logs
2. Camera connection
3. API endpoints
4. Database connectivity
EOF

# Enable and start services
echo "🔧 Enabling systemd service..."
sudo systemctl daemon-reload
sudo systemctl enable automated-attendance

# Set up database
echo "🗄️ Setting up database..."
sudo mysql -e "CREATE DATABASE IF NOT EXISTS attendance_system;"
sudo mysql -e "CREATE USER IF NOT EXISTS 'attendance_user'@'localhost' IDENTIFIED BY 'attendance123';"
sudo mysql -e "GRANT ALL PRIVILEGES ON attendance_system.* TO 'attendance_user'@'localhost';"
sudo mysql -e "FLUSH PRIVILEGES;"

# Create backup script
echo "💾 Creating backup script..."
cat > backup_system.sh << 'EOF'
#!/bin/bash

BACKUP_DIR="/opt/backups/attendance-system"
DATE=$(date +%Y%m%d_%H%M%S)

echo "💾 Creating backup: $DATE"

# Create backup directory
sudo mkdir -p $BACKUP_DIR

# Backup database
mysqldump -u attendance_user -pattendance123 attendance_system > $BACKUP_DIR/database_$DATE.sql

# Backup training data
sudo tar -czf $BACKUP_DIR/training_data_$DATE.tar.gz TrainingImage/ StudentDetails/ TrainingImageLabel/

# Backup logs
sudo tar -czf $BACKUP_DIR/logs_$DATE.tar.gz *.log

echo "✅ Backup completed: $BACKUP_DIR"
EOF

chmod +x backup_system.sh

# Final setup
echo "🎉 Setup completed!"
echo "=================================================="
echo "📁 Application installed in: /opt/attendance-system"
echo "🔧 Systemd service: automated-attendance"
echo "🗄️ Database: attendance_system"
echo "📷 Camera service: automated_camera_service.py"
echo ""
echo "🚀 To start the system:"
echo "   cd /opt/attendance-system"
echo "   ./start_system.sh"
echo ""
echo "🔧 To enable auto-start:"
echo "   sudo systemctl enable automated-attendance"
echo "   sudo systemctl start automated-attendance"
echo ""
echo "📖 Read README.md for detailed instructions"
echo "=================================================="
