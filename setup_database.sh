#!/bin/bash

echo "🗄️  Setting up MySQL Database for Attendance System..."
echo "=================================================="

# Database configuration
DB_NAME="attendance_system"
DB_USER="attendance_user"
DB_PASSWORD="attendance123"

echo "🔧 Creating database and user..."

# Create database and user
sudo mysql -u root << EOF
CREATE DATABASE IF NOT EXISTS \`$DB_NAME\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS '$DB_USER'@'localhost' IDENTIFIED BY '$DB_PASSWORD';
GRANT ALL PRIVILEGES ON \`$DB_NAME\`.* TO '$DB_USER'@'localhost';
FLUSH PRIVILEGES;
EOF

if [ $? -eq 0 ]; then
    echo "✅ Database and user created successfully"
else
    echo "❌ Failed to create database and user"
    exit 1
fi

echo "📥 Importing database tables..."

# Import tables in the correct order (due to foreign key constraints)
echo "   Importing students table..."
sudo mysql -u root $DB_NAME < attendance/db/attendance_system_students0.sql

echo "   Importing teachers table..."
sudo mysql -u root $DB_NAME < attendance/db/attendance_system_teachers0.sql

echo "   Importing teacher subjects table..."
sudo mysql -u root $DB_NAME < attendance/db/attendance_system_teacher_subjects0.sql

echo "   Importing attendance table..."
sudo mysql -u root $DB_NAME < attendance/db/attendance_system_attendance0.sql

echo "   Importing admins table..."
sudo mysql -u root $DB_NAME < attendance/db/attendance_system_admins0.sql

echo "✅ Database setup completed!"

# Test the connection
echo "🔍 Testing database connection..."
mysql -u $DB_USER -p$DB_PASSWORD -e "USE $DB_NAME; SHOW TABLES;" 2>/dev/null

if [ $? -eq 0 ]; then
    echo "✅ Database connection successful!"
    
    # Show table information
    echo "📊 Database tables:"
    mysql -u $DB_USER -p$DB_PASSWORD -e "USE $DB_NAME; SHOW TABLES;" 2>/dev/null
    
    # Show some sample data
    echo "👥 Sample students:"
    mysql -u $DB_USER -p$DB_PASSWORD -e "USE $DB_NAME; SELECT id, registration_no, name, semester, branch FROM students LIMIT 5;" 2>/dev/null
    
else
    echo "❌ Database connection failed"
    exit 1
fi

echo ""
echo "🔧 Updating .env file with database credentials..."

# Update the .env file
cat > attendance/backend/.env << EOF
# Database Configuration
MYSQL_ADDON_HOST=localhost
MYSQL_ADDON_USER=$DB_USER
MYSQL_ADDON_PASSWORD=$DB_PASSWORD
MYSQL_ADDON_DB=$DB_NAME
MYSQL_ADDON_PORT=3306

# Face Recognition API Configuration
FACE_RECOGNITION_API_URL=http://localhost:5001

# Server Configuration
PORT=5000
EOF

echo "✅ .env file updated with database credentials"
echo ""
echo "🎉 Database setup completed successfully!"
echo "=================================================="
echo "📊 Database: $DB_NAME"
echo "👤 User: $DB_USER"
echo "🔑 Password: $DB_PASSWORD"
echo "🌐 Host: localhost"
echo "🔌 Port: 3306"
echo ""
echo "📁 .env file updated in attendance/backend/.env"
echo ""
echo "🚀 You can now run the integrated system with:"
echo "   ./start_integrated_system.sh"
