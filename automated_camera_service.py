#!/usr/bin/env python3
"""
Automated Face Recognition Attendance Camera Service
Runs on your current computer to continuously monitor IP camera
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
    def __init__(self, camera_url, api_url="http://localhost:5000", detection_interval=5000):
        self.camera_url = camera_url
        self.api_url = api_url
        self.detection_interval = detection_interval
        self.is_running = False
        
    def capture_image_from_ip_camera(self):
        """Capture image from IP camera"""
        try:
            # Try different camera endpoints
            camera_urls = [
                self.camera_url,
                self.camera_url.replace('/shot.jpg', '/snapshot.cgi'),
                self.camera_url.replace('/shot.jpg', '/image.jpg'),
                self.camera_url.replace('/shot.jpg', '/capture'),
                self.camera_url.replace('/shot.jpg', '/photo.jpg')
            ]
            
            for url in camera_urls:
                try:
                    logging.info(f"🔄 Trying camera URL: {url}")
                    response = requests.get(url, timeout=10, verify=False)
                    
                    if response.status_code == 200 and len(response.content) > 1000:  # Ensure it's an image
                        logging.info(f"✅ Image captured from IP camera: {url}")
                        return response.content
                    else:
                        logging.warning(f"⚠️ Camera {url} returned status {response.status_code} or small content")
                        
                except requests.exceptions.SSLError:
                    # Try HTTP if HTTPS fails
                    http_url = url.replace('https://', 'http://')
                    try:
                        response = requests.get(http_url, timeout=10)
                        if response.status_code == 200 and len(response.content) > 1000:
                            logging.info(f"✅ Image captured from IP camera (HTTP): {http_url}")
                            return response.content
                    except:
                        continue
                        
                except Exception as e:
                    logging.debug(f"⚠️ Failed to connect to {url}: {e}")
                    continue
            
            logging.warning("⚠️ All camera URLs failed")
            return None
                
        except Exception as e:
            logging.error(f"❌ Error capturing from IP camera: {e}")
            return None
    
    def capture_image_from_usb_camera(self):
        """Capture image from USB camera (fallback)"""
        try:
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                logging.error("❌ USB camera not available")
                return None
            
            ret, frame = cap.read()
            cap.release()
            
            if ret:
                # Resize frame for better performance
                frame = cv2.resize(frame, (640, 480))
                
                # Convert to JPEG
                _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                logging.info("✅ Image captured from USB camera")
                return buffer.tobytes()
            else:
                logging.warning("⚠️ Failed to capture frame from USB camera")
                return None
                
        except Exception as e:
            logging.error(f"❌ Error capturing from USB camera: {e}")
            return None
    
    def capture_image(self):
        """Capture image from camera (IP camera preferred, USB fallback)"""
        # Try IP camera first
        if self.camera_url.startswith('http'):
            image = self.capture_image_from_ip_camera()
            if image:
                return image
        
        # Fallback to USB camera
        logging.info("🔄 Falling back to USB camera")
        return self.capture_image_from_usb_camera()
    
    def process_image(self, image):
        """Process image through face recognition API"""
        try:
            # Convert to base64
            image_base64 = base64.b64encode(image).decode('utf-8')
            
            logging.info(f"🔄 Sending image to API (size: {len(image)} bytes)")
            
            # Send to API
            response = requests.post(
                f"{self.api_url}/api/automated-attendance/process",
                json={
                    'image': f"data:image/jpeg;base64,{image_base64}",
                    'timestamp': datetime.now().isoformat()
                },
                timeout=30
            )
            
            logging.info(f"📡 API Response: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'success':
                    attendance_records = data.get('attendance_records', [])
                    logging.info(f"✅ Attendance processed: {len(attendance_records)} student(s) detected")
                    return True
                else:
                    logging.warning(f"⚠️ API returned error: {data.get('message', '')}")
                    return False
            else:
                logging.warning(f"⚠️ API error: {response.status_code}")
                try:
                    error_data = response.json()
                    logging.warning(f"⚠️ Error details: {error_data}")
                except:
                    logging.warning(f"⚠️ Response text: {response.text[:200]}")
                return False
                
        except Exception as e:
            logging.error(f"❌ Error processing image: {e}")
            return False
    
    def start_monitoring(self):
        """Start continuous monitoring"""
        self.is_running = True
        logging.info("🚀 Starting automated attendance monitoring...")
        logging.info(f"📷 Camera URL: {self.camera_url}")
        logging.info(f"🔗 API URL: {self.api_url}")
        logging.info(f"⏱️ Detection interval: {self.detection_interval}ms")
        
        frame_count = 0
        while self.is_running:
            try:
                frame_count += 1
                logging.info(f"📸 Capturing frame {frame_count}")
                
                # Capture image
                image = self.capture_image()
                
                if image is not None:
                    # Process image
                    success = self.process_image(image)
                    if success:
                        logging.info("✅ Frame processed successfully")
                    else:
                        logging.warning("⚠️ Frame processing failed")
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
        
        logging.info("🛑 Monitoring stopped")
    
    def stop_monitoring(self):
        """Stop monitoring"""
        self.is_running = False
        logging.info("⏹️ Stopping automated attendance monitoring...")
    
    def test_camera(self):
        """Test camera connection and capture a test image"""
        logging.info("🧪 Testing camera connection...")
        
        # Try to capture an image
        image = self.capture_image()
        
        if image:
            # Save test image
            test_filename = f"camera_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            with open(test_filename, 'wb') as f:
                f.write(image)
            
            logging.info(f"✅ Camera test successful! Test image saved as: {test_filename}")
            logging.info(f"📊 Image size: {len(image)} bytes")
            return True
        else:
            logging.error("❌ Camera test failed! No image captured.")
            return False

def main():
    """Main function"""
    import sys
    
    # Check if user wants to test camera
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        test_mode = True
    else:
        test_mode = False
    
    # ========================================
    # 🔧 CONFIGURE YOUR IP CAMERA HERE
    # ========================================
    
    # Replace with your IP camera URL
    CAMERA_URL = "http://192.168.29.177:8080/shot.jpg"  # ⚠️ UPDATE THIS!
    
    # Common camera URL formats:
    # Reolink: "http://CAMERA_IP/cgi-bin/snapshot.cgi"
    # Hikvision: "http://CAMERA_IP/ISAPI/Streaming/channels/101/picture"
    # Dahua: "http://CAMERA_IP/cgi-bin/snapshot.cgi"
    # Generic: "http://CAMERA_IP:8080/shot.jpg"
    
    # ========================================
    # API Configuration
    API_URL = "http://localhost:5000"  # Your backend API
    DETECTION_INTERVAL = 5000  # 5 seconds
    
    # ========================================
    # Camera Configuration
    # ========================================
    
    # If you want to use USB camera instead of IP camera, set this to None
    # CAMERA_URL = None  # This will use USB camera
    
    # ========================================
    
    logging.info("🤖 Automated Attendance Camera Service Starting...")
    logging.info(f"📷 Camera: {CAMERA_URL if CAMERA_URL else 'USB Camera'}")
    logging.info(f"🔗 API: {API_URL}")
    logging.info(f"⏱️ Interval: {DETECTION_INTERVAL}ms")
    
    # Create camera service
    if CAMERA_URL:
        camera = AutomatedAttendanceCamera(
            camera_url=CAMERA_URL,
            api_url=API_URL,
            detection_interval=DETECTION_INTERVAL
        )
    else:
        # Use USB camera
        camera = AutomatedAttendanceCamera(
            camera_url="usb",  # This will trigger USB camera mode
            api_url=API_URL,
            detection_interval=DETECTION_INTERVAL
        )
    
    # Test camera if requested
    if test_mode:
        logging.info("🧪 Running in test mode...")
        if camera.test_camera():
            logging.info("🎉 Camera test completed successfully!")
        else:
            logging.error("💥 Camera test failed!")
        return
    
    try:
        camera.start_monitoring()
    except KeyboardInterrupt:
        logging.info("🛑 Interrupted by user")
    except Exception as e:
        logging.error(f"❌ Fatal error: {e}")
    finally:
        logging.info("🧹 Cleaning up...")

if __name__ == "__main__":
    main()
