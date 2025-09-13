#!/usr/bin/env python3
"""
Face Recognition Training Improvement Script
This script helps you improve your existing face recognition model
"""

import os
import cv2
import numpy as np
from datetime import datetime

def analyze_training_data():
    """Analyze current training data quality"""
    training_path = "TrainingImage/"
    student_details_path = "StudentDetails/StudentDetails.csv"
    
    print("🔍 Analyzing Current Training Data...")
    print("=" * 50)
    
    if not os.path.exists(training_path):
        print("❌ TrainingImage directory not found!")
        return
    
    # Count photos per student
    student_photos = {}
    for filename in os.listdir(training_path):
        if filename.endswith('.jpg'):
            parts = filename.split('.')
            if len(parts) >= 3:
                student_name = parts[0]
                if student_name not in student_photos:
                    student_photos[student_name] = 0
                student_photos[student_name] += 1
    
    print("📊 Current Training Data:")
    for student, count in student_photos.items():
        status = "✅ Good" if count >= 15 else "⚠️ Needs More" if count >= 10 else "❌ Insufficient"
        print(f"  {student}: {count} photos {status}")
    
    print("\n💡 Recommendations:")
    print("  - Minimum 15 photos per person for reliable recognition")
    print("  - 20+ photos recommended for best results")
    print("  - Include different angles, lighting, and expressions")
    
    return student_photos

def check_image_quality():
    """Check quality of training images"""
    training_path = "TrainingImage/"
    
    print("\n🔍 Checking Image Quality...")
    print("=" * 50)
    
    quality_issues = []
    
    for filename in os.listdir(training_path):
        if filename.endswith('.jpg'):
            filepath = os.path.join(training_path, filename)
            
            # Load image
            img = cv2.imread(filepath)
            if img is None:
                quality_issues.append(f"{filename}: Cannot read image")
                continue
            
            height, width = img.shape[:2]
            
            # Check image size
            if width < 100 or height < 100:
                quality_issues.append(f"{filename}: Too small ({width}x{height})")
            
            # Check if image is too dark or too bright
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            mean_brightness = np.mean(gray)
            
            if mean_brightness < 50:
                quality_issues.append(f"{filename}: Too dark (brightness: {mean_brightness:.1f})")
            elif mean_brightness > 200:
                quality_issues.append(f"{filename}: Too bright (brightness: {mean_brightness:.1f})")
    
    if quality_issues:
        print("⚠️ Quality Issues Found:")
        for issue in quality_issues[:10]:  # Show first 10 issues
            print(f"  {issue}")
        if len(quality_issues) > 10:
            print(f"  ... and {len(quality_issues) - 10} more issues")
    else:
        print("✅ All images have good quality!")
    
    return quality_issues

def provide_training_tips():
    """Provide comprehensive training tips"""
    print("\n📚 Face Recognition Training Tips:")
    print("=" * 50)
    
    tips = [
        "📸 Photo Quantity:",
        "  • Minimum 15 photos per person",
        "  • Recommended 20-25 photos",
        "  • More photos = better accuracy",
        "",
        "🎯 Photo Quality:",
        "  • Good lighting (avoid shadows)",
        "  • Clear, focused images",
        "  • Face should fill 60-80% of frame",
        "  • Avoid blurry or dark images",
        "",
        "📐 Photo Angles:",
        "  • 5 photos: Front view (neutral)",
        "  • 5 photos: Slight left angle (15-20°)",
        "  • 5 photos: Slight right angle (15-20°)",
        "  • 5 photos: Different expressions",
        "  • 5 photos: Different distances",
        "",
        "💡 Best Practices:",
        "  • Use natural lighting when possible",
        "  • Avoid glasses, hats, or face coverings",
        "  • Capture in different lighting conditions",
        "  • Include slight variations in expression",
        "  • Ensure face is well-lit and visible",
        "",
        "🔄 Retraining Process:",
        "  • Delete old photos if quality is poor",
        "  • Capture new photos with better quality",
        "  • Retrain the model after adding photos",
        "  • Test recognition with different people"
    ]
    
    for tip in tips:
        print(tip)

def main():
    """Main function"""
    print("🤖 Face Recognition Training Improvement Tool")
    print("=" * 50)
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Analyze current data
    student_photos = analyze_training_data()
    
    # Check image quality
    quality_issues = check_image_quality()
    
    # Provide training tips
    provide_training_tips()
    
    print("\n🚀 Next Steps:")
    print("=" * 50)
    print("1. Use the Enhanced Face Registration component")
    print("2. Capture 20+ high-quality photos per person")
    print("3. Include different angles and expressions")
    print("4. Retrain the model after adding photos")
    print("5. Test recognition with different people")
    
    print("\n✨ Your face recognition will be much more accurate!")

if __name__ == "__main__":
    main()
