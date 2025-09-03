#!/bin/bash

# Face Recognition Attendance System Integration Startup Script
# This script starts both the Python face recognition API and Node.js backend

echo "🚀 Starting Integrated Face Recognition Attendance System..."
echo "=================================================="

# Function to check if a port is in use
check_port() {
    if lsof -Pi :$1 -sTCP:LISTEN -t >/dev/null ; then
        echo "❌ Port $1 is already in use"
        return 1
    else
        echo "✅ Port $1 is available"
        return 0
    fi
}

# Function to check Python installation
check_python() {
    if command -v python3 &> /dev/null; then
        echo "✅ Python 3 found: $(python3 --version)"
        return 0
    elif command -v python &> /dev/null; then
        echo "✅ Python found: $(python --version)"
        return 0
    else
        echo "❌ Python not found. Please install Python 3.7+"
        return 1
    fi
}

# Function to check Node.js installation
check_node() {
    if command -v node &> /dev/null; then
        echo "✅ Node.js found: $(node --version)"
        return 0
    else
        echo "❌ Node.js not found. Please install Node.js 16+"
        return 1
    fi
}

# Function to check required files
check_files() {
    local missing_files=()
    
    if [ ! -f "haarcascade_frontalface_default.xml" ]; then
        missing_files+=("haarcascade_frontalface_default.xml")
    fi
    
    if [ ! -f "face_recognition_api.py" ]; then
        missing_files+=("face_recognition_api.py")
    fi
    
    if [ ! -f "requirements.txt" ]; then
        missing_files+=("requirements.txt")
    fi
    
    if [ ! -d "attendance/backend" ]; then
        missing_files+=("attendance/backend directory")
    fi
    
    if [ ${#missing_files[@]} -eq 0 ]; then
        echo "✅ All required files found"
        return 0
    else
        echo "❌ Missing required files:"
        for file in "${missing_files[@]}"; do
            echo "   - $file"
        done
        return 1
    fi
}

# Function to install Python dependencies
install_python_deps() {
    echo "📦 Installing Python dependencies..."
    if command -v python3 &> /dev/null; then
        python3 -m pip install -r requirements.txt
    else
        python -m pip install -r requirements.txt
    fi
    
    if [ $? -eq 0 ]; then
        echo "✅ Python dependencies installed successfully"
    else
        echo "❌ Failed to install Python dependencies"
        return 1
    fi
}

# Function to install Node.js dependencies
install_node_deps() {
    echo "📦 Installing Node.js dependencies..."
    cd attendance/backend
    npm install
    if [ $? -eq 0 ]; then
        echo "✅ Node.js dependencies installed successfully"
        cd ../..
    else
        echo "❌ Failed to install Node.js dependencies"
        cd ../..
        return 1
    fi
}

# Function to start Python face recognition API
start_python_api() {
    echo "🐍 Starting Python Face Recognition API..."
    if [ -d "face_recognition_env" ]; then
        source face_recognition_env/bin/activate
        python face_recognition_api.py &
    else
        if command -v python3 &> /dev/null; then
            python3 face_recognition_api.py &
        else
            python face_recognition_api.py &
        fi
    fi
    
    PYTHON_PID=$!
    echo "✅ Python API started with PID: $PYTHON_PID"
    
    # Wait a bit for the API to start
    sleep 3
    
    # Check if API is responding
    if curl -s http://localhost:5001/api/face-recognition/check-system > /dev/null; then
        echo "✅ Python API is responding"
    else
        echo "❌ Python API is not responding"
        return 1
    fi
}

# Function to start Node.js backend
start_node_backend() {
    echo "🟢 Starting Node.js Backend..."
    cd attendance/backend
    
    # Check if .env file exists
    if [ ! -f ".env" ]; then
        echo "⚠️  .env file not found. Creating template..."
        cat > .env << EOF
# Database Configuration
MYSQL_ADDON_HOST=localhost
MYSQL_ADDON_USER=root
MYSQL_ADDON_PASSWORD=your_password
MYSQL_ADDON_DB=attendance_system
MYSQL_ADDON_PORT=3306

# Face Recognition API Configuration
FACE_RECOGNITION_API_URL=http://localhost:5001

# Server Configuration
PORT=5000
EOF
        echo "📝 Please update .env file with your database credentials"
    fi
    
    npm run dev &
    NODE_PID=$!
    echo "✅ Node.js backend started with PID: $NODE_PID"
    
    # Wait a bit for the backend to start
    sleep 3
    
    # Check if backend is responding
    if curl -s http://localhost:5000/api/face-recognition/status > /dev/null; then
        echo "✅ Node.js backend is responding"
    else
        echo "❌ Node.js backend is not responding"
        cd ../..
        return 1
    fi
    
    cd ../..
}

# Function to start React frontend
start_react_frontend() {
    echo "⚛️  Starting React Frontend..."
    cd attendance/frontend
    
    # Check if dependencies are installed
    if [ ! -d "node_modules" ]; then
        echo "📦 Installing React dependencies..."
        npm install
    fi
    
    npm run dev &
    REACT_PID=$!
    echo "✅ React frontend started with PID: $REACT_PID"
    cd ../..
}

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "🛑 Shutting down services..."
    
    if [ ! -z "$PYTHON_PID" ]; then
        echo "🛑 Stopping Python API (PID: $PYTHON_PID)..."
        kill $PYTHON_PID 2>/dev/null
    fi
    
    if [ ! -z "$NODE_PID" ]; then
        echo "🛑 Stopping Node.js backend (PID: $NODE_PID)..."
        kill $NODE_PID 2>/dev/null
    fi
    
    if [ ! -z "$REACT_PID" ]; then
        echo "🛑 Stopping React frontend (PID: $REACT_PID)..."
        kill $REACT_PID 2>/dev/null
    fi
    
    echo "✅ All services stopped"
    exit 0
}

# Set trap for cleanup
trap cleanup SIGINT SIGTERM

# Main execution
echo "🔍 Checking system requirements..."

# Check installations
if ! check_python || ! check_node; then
    echo "❌ System requirements not met. Please install missing components."
    exit 1
fi

# Check files
if ! check_files; then
    echo "❌ Required files missing. Please ensure all files are present."
    exit 1
fi

# Check ports
echo "🔍 Checking port availability..."
if ! check_port 5001; then
    echo "❌ Please free up port 5001 or modify the Python API port"
    exit 1
fi

if ! check_port 5000; then
    echo "❌ Please free up port 5000 or modify the Node.js backend port"
    exit 1
fi

# Install dependencies if needed
echo "📦 Checking dependencies..."
if [ ! -d "attendance/backend/node_modules" ]; then
    if ! install_node_deps; then
        exit 1
    fi
fi

# Check Python dependencies
if ! python3 -c "import flask, cv2, PIL" 2>/dev/null; then
    if ! install_python_deps; then
        exit 1
    fi
fi

echo ""
echo "🚀 Starting services..."

# Start Python API
if ! start_python_api; then
    echo "❌ Failed to start Python API"
    exit 1
fi

# Start Node.js backend
if ! start_node_backend; then
    echo "❌ Failed to start Node.js backend"
    cleanup
    exit 1
fi

# Start React frontend
start_react_frontend

echo ""
echo "🎉 All services started successfully!"
echo "=================================================="
echo "🌐 Face Recognition API: http://localhost:5001"
echo "🔧 Node.js Backend: http://localhost:5000"
echo "⚛️  React Frontend: http://localhost:5173"
echo ""
echo "📱 Open http://localhost:5173 in your browser to access the system"
echo "🛑 Press Ctrl+C to stop all services"
echo ""

# Wait for user interrupt
wait
