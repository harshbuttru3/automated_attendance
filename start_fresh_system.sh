#!/bin/bash

echo "🚀 Starting Fresh Face Recognition Attendance System"
echo "=================================================="

# Check if virtual environment exists
if [ ! -d "face_recognition_env" ]; then
    echo "❌ Virtual environment not found. Please run setup first."
    exit 1
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source face_recognition_env/bin/activate

# Check if face recognition API is running
echo "🔍 Checking if face recognition API is running..."
if curl -s http://localhost:5001/api/face-recognition/check-system > /dev/null; then
    echo "✅ Face recognition API is already running"
else
    echo "🚀 Starting face recognition API..."
    python3 face_recognition_api.py &
    sleep 3
fi

# Check if backend is running
echo "🔍 Checking if backend is running..."
if curl -s http://localhost:5000/api/health > /dev/null; then
    echo "✅ Backend is already running"
else
    echo "🚀 Starting backend..."
    cd attendance/backend
    npm start &
    cd ../..
    sleep 3
fi

# Check if frontend is running
echo "🔍 Checking if frontend is running..."
if curl -s http://localhost:5173 > /dev/null; then
    echo "✅ Frontend is already running"
else
    echo "🚀 Starting frontend..."
    cd attendance/frontend
    npm run dev &
    cd ../..
    sleep 5
fi

echo ""
echo "🎉 System is ready!"
echo "==================="
echo "📱 Frontend: http://localhost:5173"
echo "🔧 Backend: http://localhost:5000"
echo "🤖 Face Recognition API: http://localhost:5001"
echo ""
echo "📝 Next steps:"
echo "1. Register students: python3 register_students.py"
echo "2. Test live recognition: python3 live_face_recognition_display.py"
echo "3. Use web interface: http://localhost:5173"
echo ""
echo "Press Ctrl+C to stop all services"

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Shutting down services..."
    
    # Kill face recognition API
    pkill -f "face_recognition_api.py"
    
    # Kill backend
    pkill -f "npm start"
    
    # Kill frontend
    pkill -f "npm run dev"
    
    echo "✅ All services stopped"
    exit 0
}

# Set trap to cleanup on script exit
trap cleanup SIGINT SIGTERM

# Keep script running
while true; do
    sleep 1
done
