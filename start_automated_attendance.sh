#!/bin/bash

# 🤖 Start Automated Face Recognition Attendance System
# This script starts the automated camera service on your current computer

echo "🚀 Starting Automated Attendance System..."
echo "=================================================="

# Check if Python virtual environment exists
if [ -d "face_recognition_env" ]; then
    echo "🐍 Activating Python virtual environment..."
    source face_recognition_env/bin/activate
else
    echo "⚠️  Python virtual environment not found. Creating one..."
    python3 -m venv face_recognition_env
    source face_recognition_env/bin/activate
    
    echo "📦 Installing required packages..."
    pip install requests opencv-python
fi

# Check if automated camera service exists
if [ ! -f "automated_camera_service.py" ]; then
    echo "❌ automated_camera_service.py not found!"
    echo "Please make sure the file exists in the current directory."
    exit 1
fi

# Check if the system is running
echo "🔍 Checking if attendance system is running..."

# Check Python API
if curl -s http://localhost:5001/api/face-recognition/check-system > /dev/null; then
    echo "✅ Python Face Recognition API: Running"
else
    echo "❌ Python Face Recognition API: Not running"
    echo "Please start the integrated system first: ./start_integrated_system.sh"
    exit 1
fi

# Check Node.js backend
if curl -s http://localhost:5000/api/automated-attendance/status > /dev/null; then
    echo "✅ Node.js Backend: Running"
else
    echo "❌ Node.js Backend: Not running"
    echo "Please start the integrated system first: ./start_integrated_system.sh"
    exit 1
fi

echo ""
echo "🎯 Configuration:"
echo "📷 Camera URL: Check automated_camera_service.py line 150"
echo "🔗 API URL: http://localhost:5000"
echo "⏱️ Detection Interval: 5 seconds"
echo ""

# Ask user to confirm
read -p "Do you want to start the automated camera service? (y/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "❌ Cancelled by user"
    exit 0
fi

echo ""
echo "🎯 Choose an option:"
echo "1) Test camera connection"
echo "2) Start automated attendance service"
echo "3) Exit"
echo ""
read -p "Enter your choice (1-3): " choice

case $choice in
    1)
        echo ""
        echo "🧪 Testing camera connection..."
        echo "📝 Test results will be saved to camera_test_*.jpg"
        echo "=================================================="
        python automated_camera_service.py --test
        ;;
    2)
        echo ""
        echo "🚀 Starting automated camera service..."
        echo "📝 Logs will be saved to: automated_attendance.log"
        echo "🛑 Press Ctrl+C to stop the service"
        echo "=================================================="
        python automated_camera_service.py
        ;;
    3)
        echo "❌ Exiting..."
        exit 0
        ;;
    *)
        echo "❌ Invalid choice. Exiting..."
        exit 1
        ;;
esac
