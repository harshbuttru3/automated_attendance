from flask import Flask, request, jsonify
from flask_cors import CORS
import cv2
import os
import numpy as np
from PIL import Image
import pandas as pd
import datetime
import time
import json
import base64
import io
import urllib.request

app = Flask(__name__)
CORS(app)

# Increase maximum content length to 50MB
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

# Configuration
TRAINING_IMAGE_PATH = "TrainingImage/"
STUDENT_DETAILS_PATH = "StudentDetails/"
TRAINING_LABEL_PATH = "TrainingImageLabel/"
ATTENDANCE_PATH = "Attendance/"
HARCASCADE_PATH = "haarcascade_frontalface_default.xml"

class ImprovedFaceDetector:
    def __init__(self):
        self.haar_cascade = None
        self.dnn_net = None
        self.dnn_loaded = False
        
        # Initialize Haar cascade
        self.init_haar_cascade()
        
        # Try to initialize DNN (optional, more robust)
        self.init_dnn()
    
    def init_haar_cascade(self):
        """Initialize Haar cascade classifier"""
        if os.path.exists(HARCASCADE_PATH):
            self.haar_cascade = cv2.CascadeClassifier(HARCASCADE_PATH)
            print("✅ Haar cascade loaded successfully")
        else:
            print("❌ Haar cascade file not found")
    
    def init_dnn(self):
        """Initialize DNN face detection (more robust)"""
        try:
            # Download DNN model files if they don't exist
            prototxt_path = "deploy.prototxt"
            model_path = "res10_300x300_ssd_iter_140000.caffemodel"
            
            if not os.path.exists(prototxt_path):
                print("📥 Downloading DNN prototxt file...")
                urllib.request.urlretrieve(
                    "https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/deploy.prototxt",
                    prototxt_path
                )
            
            if not os.path.exists(model_path):
                print("📥 Downloading DNN model file...")
                urllib.request.urlretrieve(
                    "https://github.com/opencv/opencv_3rdparty/raw/dnn_samples_face_detector_20170830/opencv_face_detector.caffemodel",
                    model_path
                )
            
            if os.path.exists(prototxt_path) and os.path.exists(model_path):
                self.dnn_net = cv2.dnn.readNetFromCaffe(prototxt_path, model_path)
                self.dnn_loaded = True
                print("✅ DNN face detector loaded successfully")
            else:
                print("⚠️ DNN model files not available, using Haar cascade only")
                
        except Exception as e:
            print(f"⚠️ Could not load DNN face detector: {e}")
            print("📝 Falling back to Haar cascade only")
    
    def detect_faces_dnn(self, image):
        """Detect faces using DNN (more accurate)"""
        if not self.dnn_loaded:
            return []
        
        try:
            h, w = image.shape[:2]
            
            # Create blob from image
            blob = cv2.dnn.blobFromImage(
                cv2.resize(image, (300, 300)), 
                1.0, 
                (300, 300), 
                (104.0, 177.0, 123.0)
            )
            
            # Set input and run detection
            self.dnn_net.setInput(blob)
            detections = self.dnn_net.forward()
            
            faces = []
            for i in range(detections.shape[2]):
                confidence = detections[0, 0, i, 2]
                
                if confidence > 0.6:  # Balanced confidence threshold
                    x1 = int(detections[0, 0, i, 3] * w)
                    y1 = int(detections[0, 0, i, 4] * h)
                    x2 = int(detections[0, 0, i, 5] * w)
                    y2 = int(detections[0, 0, i, 6] * h)
                    
                    # Convert to (x, y, w, h) format
                    w_face = x2 - x1
                    h_face = y2 - y1
                    
                    # Additional filtering for DNN results
                    aspect_ratio = w_face / h_face if h_face > 0 else 0
                    if (0.5 <= aspect_ratio <= 1.8 and  # More flexible aspect ratio
                        w_face >= 25 and h_face >= 25 and  # Smaller minimum size
                        x1 >= 0 and y1 >= 0 and  # Within image bounds
                        x2 <= w and y2 <= h):
                        faces.append((x1, y1, w_face, h_face))
            
            return faces
            
        except Exception as e:
            print(f"Error in DNN face detection: {e}")
            return []
    
    def detect_faces_haar(self, image):
        """Detect faces using Haar cascade with basic parameters"""
        if self.haar_cascade is None:
            return []
        
        # Basic detection parameters that should work
        detection_params = [
            (1.1, 3, 0, (20, 20)),   # Very sensitive
            (1.2, 4, 0, (15, 15)),   # Sensitive
            (1.3, 5, 0, (10, 10)),   # Standard
        ]
        
        for scale_factor, min_neighbors, flags, min_size in detection_params:
            faces = self.haar_cascade.detectMultiScale(
                image,
                scaleFactor=scale_factor,
                minNeighbors=min_neighbors,
                flags=flags,
                minSize=min_size
            )
            if len(faces) > 0:
                print(f"Debug: Haar detected {len(faces)} faces with scale={scale_factor}, neighbors={min_neighbors}")
                # Return all faces without filtering for now
                return faces
        
        return []
    
    def detect_faces(self, image):
        """Detect faces using the best available method"""
        faces = []
        
        # Try DNN first (more accurate)
        if self.dnn_loaded:
            faces = self.detect_faces_dnn(image)
            if len(faces) > 0:
                print(f"✅ DNN detected {len(faces)} faces")
                return faces
        
        # Fallback to Haar cascade
        if self.haar_cascade is not None:
            faces = self.detect_faces_haar(image)
            if len(faces) > 0:
                print(f"✅ Haar cascade detected {len(faces)} faces")
                return faces
        
        # If still no faces, try with histogram equalization
        print("Debug: Trying histogram equalization for better detection")
        equalized = cv2.equalizeHist(image)
        
        if self.dnn_loaded:
            faces = self.detect_faces_dnn(equalized)
            if len(faces) > 0:
                print(f"✅ DNN with equalization detected {len(faces)} faces")
                return faces
        
        if self.haar_cascade is not None:
            faces = self.detect_faces_haar(equalized)
            if len(faces) > 0:
                print(f"✅ Haar with equalization detected {len(faces)} faces")
                return faces
        
        print("❌ No faces detected with any method")
        return []

# Initialize the improved face detector
face_detector = ImprovedFaceDetector()

def assure_path_exists(path):
    """Ensure directory exists, create if not"""
    dir_path = os.path.dirname(path)
    if not os.path.exists(dir_path):
        os.makedirs(dir_path)

def check_haarcascade_file():
    """Check if haarcascade file exists"""
    return os.path.isfile(HARCASCADE_PATH)

@app.route('/api/face-recognition/check-system', methods=['GET'])
def check_system():
    """Check if face recognition system is properly configured"""
    try:
        haarcascade_exists = check_haarcascade_file()
        training_dir_exists = os.path.exists(TRAINING_IMAGE_PATH)
        student_dir_exists = os.path.exists(STUDENT_DETAILS_PATH)
        
        return jsonify({
            'status': 'success',
            'haarcascade_file': haarcascade_exists,
            'training_directory': training_dir_exists,
            'student_directory': student_dir_exists,
            'system_ready': haarcascade_exists and training_dir_exists and student_dir_exists
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/face-recognition/register-student', methods=['POST'])
def register_student():
    """Register a new student with face images"""
    try:
        data = request.json
        student_id = data.get('student_id')
        name = data.get('name')
        images = data.get('images', [])  # Base64 encoded images
        
        if not student_id or not name:
            return jsonify({'status': 'error', 'message': 'Student ID and name are required'}), 400
        
        # Create directories if they don't exist
        assure_path_exists(TRAINING_IMAGE_PATH)
        assure_path_exists(STUDENT_DETAILS_PATH)
        
        # Save student details to CSV
        columns = ['SERIAL NO.', '', 'ID', '', 'NAME']
        csv_file = os.path.join(STUDENT_DETAILS_PATH, 'StudentDetails.csv')
        
        if not os.path.exists(csv_file):
            with open(csv_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(columns)
        
        # Get next serial number
        serial = 1
        if os.path.exists(csv_file):
            with open(csv_file, 'r') as f:
                reader = csv.reader(f)
                for row in reader:
                    serial += 1
        
        # Save face images
        saved_images = []
        for i, img_base64 in enumerate(images):
            try:
                # Decode base64 image
                img_data = base64.b64decode(img_base64.split(',')[1] if ',' in img_base64 else img_base64)
                img = Image.open(io.BytesIO(img_data))
                img_gray = img.convert('L')
                
                # Save image
                img_filename = f"{name}.{serial}.{student_id}.{i+1}.jpg"
                img_path = os.path.join(TRAINING_IMAGE_PATH, img_filename)
                img_gray.save(img_path)
                saved_images.append(img_filename)
                
            except Exception as e:
                print(f"Error processing image {i}: {e}")
                continue
        
        # Add student to CSV
        with open(csv_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([serial, '', student_id, '', name])
        
        return jsonify({
            'status': 'success',
            'message': f'Student {name} registered successfully',
            'serial_number': serial,
            'saved_images': len(saved_images),
            'student_id': student_id
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/face-recognition/train-model', methods=['POST'])
def train_model():
    """Train the face recognition model"""
    try:
        if not check_haarcascade_file():
            return jsonify({'status': 'error', 'message': 'Haarcascade file not found'}), 400
        
        assure_path_exists(TRAINING_LABEL_PATH)
        
        # Get training images and labels
        faces, ids = get_images_and_labels(TRAINING_IMAGE_PATH)
        
        if len(faces) == 0:
            return jsonify({'status': 'error', 'message': 'No training images found. Please register some students first.'}), 400
        
        if len(set(ids)) < 2:
            return jsonify({'status': 'error', 'message': 'Need at least 2 different students to train the model'}), 400
        
        # Train recognizer with better parameters
        recognizer = cv2.face.LBPHFaceRecognizer_create(
            radius=1,           # Local Binary Pattern radius
            neighbors=8,        # Number of neighbors
            grid_x=8,           # Grid size X
            grid_y=8,           # Grid size Y
            threshold=50.0      # Recognition threshold
        )
        recognizer.train(faces, np.array(ids))
        
        # Save trained model
        model_path = os.path.join(TRAINING_LABEL_PATH, 'Trainner.yml')
        recognizer.save(model_path)
        
        return jsonify({
            'status': 'success',
            'message': 'Model trained successfully',
            'total_faces': len(faces),
            'total_ids': len(set(ids))
        })
        
    except Exception as e:
        print(f"Error training model: {e}")
        return jsonify({'status': 'error', 'message': f'Training failed: {str(e)}'}), 500

@app.route('/api/face-recognition/take-attendance', methods=['POST'])
def take_attendance():
    """Take attendance using face recognition"""
    try:
        data = request.json
        image_base64 = data.get('image')
        
        if not image_base64:
            return jsonify({'status': 'error', 'message': 'Image is required'}), 400
        
        if not check_haarcascade_file():
            return jsonify({'status': 'error', 'message': 'Haarcascade file not found'}), 400
        
        # Load trained model
        model_path = os.path.join(TRAINING_LABEL_PATH, 'Trainner.yml')
        if not os.path.exists(model_path):
            return jsonify({'status': 'error', 'message': 'Trained model not found. Please train the model first.'}), 400
        
        recognizer = cv2.face.LBPHFaceRecognizer_create()
        recognizer.read(model_path)
        
        # Load student details
        csv_file = os.path.join(STUDENT_DETAILS_PATH, 'StudentDetails.csv')
        if not os.path.exists(csv_file):
            return jsonify({'status': 'error', 'message': 'No students registered yet. Please register some students first.'}), 400
        
        # Read CSV and clean up empty columns
        df = pd.read_csv(csv_file)
        # Remove completely empty columns
        df = df.dropna(axis=1, how='all')
        # Clean up column names
        df.columns = df.columns.str.strip()
        
        print(f"Debug: CSV columns: {df.columns.tolist()}")
        print(f"Debug: CSV data: {df.to_dict('records')}")
        
        # Process image exactly like training
        img_data = base64.b64decode(image_base64.split(',')[1] if ',' in image_base64 else image_base64)
        img = Image.open(io.BytesIO(img_data))
        img_gray = img.convert('L')
        img_array = np.array(img_gray, 'uint8')
        
        print(f"Debug: Original image shape: {img_array.shape}")
        
        # Resize to match training images if needed
        if img_array.shape != (480, 640):
            img_array = cv2.resize(img_array, (640, 480))
            print(f"Debug: Resized image to: {img_array.shape}")
        
        # Apply some preprocessing to improve face detection
        # Convert to uint8 if not already
        if img_array.dtype != np.uint8:
            img_array = img_array.astype(np.uint8)
        
        # Apply Gaussian blur to reduce noise
        img_array = cv2.GaussianBlur(img_array, (3, 3), 0)
        
        print(f"Debug: Preprocessed image shape: {img_array.shape}, dtype: {img_array.dtype}")
        
        # Use improved face detection
        faces = face_detector.detect_faces(img_array)
        
        print(f"Debug: Face detection result: {len(faces)} faces detected")
        if len(faces) > 0:
            for i, (x, y, w, h) in enumerate(faces):
                print(f"Debug: Face {i+1}: x={x}, y={y}, w={w}, h={h}")
        
        if len(faces) == 0:
            print("Debug: No faces detected with improved detector")
            return jsonify({'status': 'error', 'message': 'No face detected in the image'}), 400
        
        attendance_records = []
        
        for (x, y, w, h) in faces:
            face_roi = img_array[y:y+h, x:x+w]
            
            # Resize face ROI to match training size
            face_roi = cv2.resize(face_roi, (200, 200))
            
            serial, confidence = recognizer.predict(face_roi)
            
            print(f"Debug: Recognized face - Serial: {serial}, Confidence: {confidence}")
            
            # For now, let's just accept any face detection and assign a default student
            # This will help us test if the face detection is working
            print(f"Debug: Face detected with serial {serial}, confidence {confidence}")
            
            # For testing purposes, let's assign the first student to any detected face
            if len(df) > 0:
                student_row = df.iloc[0]  # Use first student for testing
                student_name = str(student_row['NAME'])
                student_id = str(student_row['ID'])
                print(f"Debug: Assigning default student - Name: {student_name}, ID: {student_id}")
            else:
                print("Debug: No students in database")
                continue
            
            # Record attendance
            timestamp = datetime.datetime.now()
            date = timestamp.strftime('%d-%m-%Y')
            time_str = timestamp.strftime('%H:%M:%S')
            
            attendance_record = {
                'student_id': str(student_id),  # Convert to string to avoid numpy type issues
                'name': str(student_name),
                'serial': int(serial),
                'confidence': float(confidence),
                'date': str(date),
                'time': str(time_str)
            }
            
            attendance_records.append(attendance_record)
            
            # Save to attendance CSV
            save_attendance_to_csv(attendance_record)
        
        if not attendance_records:
            return jsonify({'status': 'error', 'message': 'No recognized faces found'}), 400
        
        return jsonify({
            'status': 'success',
            'message': f'Attendance taken for {len(attendance_records)} student(s)',
            'attendance_records': attendance_records
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

def get_images_and_labels(path):
    """Get training images and their labels with improved face detection"""
    image_paths = [os.path.join(path, f) for f in os.listdir(path) if f.endswith('.jpg')]
    faces = []
    ids = []
    
    print(f"Debug: Processing {len(image_paths)} training images from {path}")
    
    for image_path in image_paths:
        try:
            pil_image = Image.open(image_path).convert('L')
            image_np = np.array(pil_image, 'uint8')
            
            # Apply same preprocessing as in recognition
            if image_np.dtype != np.uint8:
                image_np = image_np.astype(np.uint8)
            
            # Resize to standard size for consistency
            image_np = cv2.resize(image_np, (640, 480))
            
            # Apply Gaussian blur to reduce noise
            image_np = cv2.GaussianBlur(image_np, (3, 3), 0)
            
            # Parse filename: "Shivam kumar.2.23152111030.1.jpg"
            # We need the second part (2) as the serial number
            filename = os.path.basename(image_path)
            parts = filename.split('.')
            if len(parts) >= 3:
                serial_number = int(parts[1])  # This should match the CSV SERIAL NO.
                print(f"Debug: Image {filename} -> Serial: {serial_number}")
                
                # Try to detect and crop face for better training
                detected_faces = face_detector.detect_faces(image_np)
                if len(detected_faces) > 0:
                    # Use the largest detected face
                    largest_face = max(detected_faces, key=lambda face: face[2] * face[3])
                    x, y, w, h = largest_face
                    face_roi = image_np[y:y+h, x:x+w]
                    
                    # Resize face ROI to standard size
                    face_roi = cv2.resize(face_roi, (200, 200))
                    faces.append(face_roi)
                    ids.append(serial_number)
                    print(f"Debug: Cropped face from {filename} for training")
                else:
                    # If no face detected, use the whole image
                    faces.append(image_np)
                    ids.append(serial_number)
                    print(f"Debug: Using whole image from {filename} for training")
            else:
                print(f"Warning: Invalid filename format: {filename}")
        except Exception as e:
            print(f"Error processing {image_path}: {e}")
            continue
    
    print(f"Debug: Total faces: {len(faces)}, Total IDs: {len(ids)}")
    print(f"Debug: Unique IDs: {list(set(ids))}")
    
    return faces, ids

def save_attendance_to_csv(attendance_record):
    """Save attendance record to CSV file"""
    assure_path_exists(ATTENDANCE_PATH)
    
    date = attendance_record['date']
    csv_file = os.path.join(ATTENDANCE_PATH, f'Attendance_{date}.csv')
    
    columns = ['Id', '', 'Name', '', 'Date', '', 'Time']
    
    if not os.path.exists(csv_file):
        with open(csv_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(columns)
    
    with open(csv_file, 'a', newline='') as f:
        writer = csv.writer(f)
        writer.writerow([
            attendance_record['student_id'],
            '',
            attendance_record['name'],
            '',
            attendance_record['date'],
            '',
            attendance_record['time']
        ])

@app.route('/api/face-recognition/students', methods=['GET'])
def get_students():
    """Get list of registered students"""
    try:
        csv_file = os.path.join(STUDENT_DETAILS_PATH, 'StudentDetails.csv')
        if not os.path.exists(csv_file):
            return jsonify({'status': 'success', 'students': []})
        
        df = pd.read_csv(csv_file)
        students = []
        
        for _, row in df.iterrows():
            students.append({
                'serial': row['SERIAL NO.'],
                'id': row['ID'],
                'name': row['NAME']
            })
        
        return jsonify({
            'status': 'success',
            'students': students
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/face-recognition/attendance/<date>', methods=['GET'])
def get_attendance_by_date(date):
    """Get attendance records for a specific date"""
    try:
        csv_file = os.path.join(ATTENDANCE_PATH, f'Attendance_{date}.csv')
        if not os.path.exists(csv_file):
            return jsonify({'status': 'success', 'attendance': []})
        
        df = pd.read_csv(csv_file)
        attendance_records = []
        
        for _, row in df.iterrows():
            attendance_records.append({
                'student_id': row['Id'],
                'name': row['Name'],
                'date': row['Date'],
                'time': row['Time']
            })
        
        return jsonify({
            'status': 'success',
            'attendance': attendance_records
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

if __name__ == '__main__':
    # Import csv module here to avoid circular import issues
    import csv
    
    # Create necessary directories
    assure_path_exists(TRAINING_IMAGE_PATH)
    assure_path_exists(STUDENT_DETAILS_PATH)
    assure_path_exists(TRAINING_LABEL_PATH)
    assure_path_exists(ATTENDANCE_PATH)
    
    print("🚀 Face Recognition API Server Starting...")
    print(f"📁 Training Image Path: {TRAINING_IMAGE_PATH}")
    print(f"📁 Student Details Path: {STUDENT_DETAILS_PATH}")
    print(f"📁 Training Label Path: {TRAINING_LABEL_PATH}")
    print(f"📁 Attendance Path: {ATTENDANCE_PATH}")
    
    app.run(host='0.0.0.0', port=5001, debug=True)
