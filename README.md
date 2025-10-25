# 🔐 FaceSecure - Advanced Face-Based File Security System

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0.0-green)](https://flask.palletsprojects.com/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0%2B-orange)](https://www.mysql.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

> **Secure your files with facial recognition technology.** FaceSecure is an advanced biometric authentication system that combines face recognition with AES-256 encryption to provide military-grade file security.

---

## 📋 Table of Contents

- [Features](#-features)
- [Technology Stack](#-technology-stack)
- [System Architecture](#-system-architecture)
- [Installation](#-installation)
- [Quick Start](#-quick-start)
- [Usage](#-usage)
- [Project Structure](#-project-structure)
- [API Documentation](#-api-documentation)
- [Database Schema](#-database-schema)
- [Security Features](#-security-features)
- [Troubleshooting](#-troubleshooting)
- [Contributing](#-contributing)
- [License](#-license)

---

## ✨ Features

### 🎯 Core Features

- **🔐 Face Recognition Authentication**
  - Multi-frame face capture (5 frames for robustness)
  - Haar Cascade-based face detection
  - Advanced feature extraction using multiple algorithms
  - Liveness detection to prevent spoofing attacks

- **🔒 Military-Grade Encryption**
  - AES-256 encryption (Fernet)
  - PBKDF2-HMAC-SHA256 key derivation
  - Unique encryption key per file
  - Secure file deletion (3-pass overwrite)

- **📁 Secure File Management**
  - Upload and encrypt files
  - Lock/unlock files with face verification
  - Preview encrypted files (images & text)
  - Download decrypted files
  - Secure file deletion

- **👥 User Management**
  - User registration with face enrollment
  - Face-based login authentication
  - Account lockout after failed attempts
  - Session management with 30-minute timeout

- **📊 Admin Dashboard**
  - System statistics and analytics
  - User management and monitoring
  - Login attempt logs
  - File access audit trail
  - System health monitoring

- **📈 Analytics & Monitoring**
  - Real-time system statistics
  - User activity tracking
  - Login success/failure rates
  - File access patterns
  - Chart generation and visualization

---

## 🛠️ Technology Stack

### Backend
- **Framework**: Flask 3.0.0
- **Language**: Python 3.8+
- **Database**: MySQL 8.0+
- **Session Management**: File-based Flask sessions

### Computer Vision & ML
- **Face Detection**: OpenCV (Haar Cascade)
- **Feature Extraction**: 
  - Shi-Tomasi Corner Detection
  - Canny Edge Detection
  - Gabor Filters
  - Local Binary Patterns (LBP)
- **Liveness Detection**: Optical flow analysis
- **Quality Assessment**: Image quality metrics

### Security & Encryption
- **Encryption**: Cryptography library (Fernet/AES-256)
- **Password Hashing**: bcrypt
- **Key Derivation**: PBKDF2-HMAC-SHA256

### Frontend
- **Framework**: Bootstrap 5
- **Real-time Features**: WebRTC for camera access
- **Visualization**: Canvas for face detection overlay
- **Charts**: Matplotlib, Seaborn, Pandas

### Additional Tools
- **Rate Limiting**: Flask-Limiter
- **CORS**: Flask-CORS
- **Analytics**: Streamlit (optional dashboard)

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     FaceSecure System                        │
├────────��────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────────┐         ┌──────────────────┐          │
│  │   Web Browser    │◄────────►│   Flask Server   │          │
│  │  (Bootstrap 5)   │         │   (Python 3.8+)  │          │
│  └──────────────────┘         └──────────────────┘          │
│         ▲                              │                     │
│         │                              ▼                     │
│         │                      ┌──────────────────┐          │
│         │                      │  Face Recognition│          │
│         │                      │  & Encryption    │          │
│         │                      │  Modules         │          │
│         │                      └──────────────────┘          │
│         │                              │                     │
│         │                              ▼                     │
│         └──────────────────────────────────────┐             │
│                                                │             │
│                                        ┌──────────────────┐  │
│                                        │   MySQL 8.0+     │  │
│                                        │   Database       │  │
│                                        └──────────────────┘  │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │         Encrypted File Storage                       │   │
│  │         (uploads/encrypted/)                         │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                               │
└───────────────────────────��───────────────────────────────���─┘
```

---

## 📦 Installation

### Prerequisites

- **Python 3.8+** - [Download](https://www.python.org/downloads/)
- **MySQL 8.0+** - [Download](https://www.mysql.com/downloads/)
- **Webcam** - For face capture and authentication
- **Git** - For cloning the repository

### Step 1: Clone Repository

```bash
git clone https://github.com/yourusername/facesecure.git
cd facesecure
```

### Step 2: Create Database

```bash
mysql -u root -p

# In MySQL shell:
CREATE DATABASE facesecure_db;
EXIT;
```

### Step 3: Configure Database Password

Edit `database/config.py`:

```python
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': 'YOUR_MYSQL_PASSWORD',  # ← Update this
    'database': 'facesecure_db',
}
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

This will install all required packages (takes 5-10 minutes).

### Step 5: Initialize Database

```bash
python database/db_setup.py
```

You should see:
```
✓ Database setup completed successfully!
```

### Step 6: Start Application

```bash
python run.py
```

Or directly:
```bash
python app.py
```

### Step 7: Access Application

Open your browser and navigate to:
```
http://localhost:5000
```

---

## 🚀 Quick Start

### 1. Register a New User

1. Click **"Register"** on the home page
2. Enter username and email
3. Click **"Start Face Capture"**
4. Position your face in the frame
5. Capture 5 frames by clicking the capture button
6. Click **"Register"** to complete

### 2. Login with Face

1. Click **"Login"** on the home page
2. Enter your username
3. Position your face in the frame
4. Click **"Verify & Login"**
5. If authenticated, you'll be redirected to dashboard

### 3. Upload Files

1. Go to **Dashboard**
2. Drag & drop files or click **"Browse Files"**
3. Supported formats: PDF, DOCX, TXT, PNG, JPG, JPEG, GIF
4. Maximum file size: 10MB
5. Files are automatically encrypted

### 4. Manage Files

- **Unlock**: Click unlock button and verify with face
- **Download**: Download decrypted file
- **Preview**: View images and text files
- **Lock**: Lock file again
- **Delete**: Permanently delete file

### 5. Admin Dashboard

- **Username**: admin
- **Password**: Your registered face
- Access at: `http://localhost:5000/admin`

---

## 📖 Usage

### User Registration Flow

```
1. User visits registration page
2. Enters username and email
3. Captures 5 face frames
4. System extracts features from frames
5. Features are averaged for robustness
6. Template is stored in database
7. User account is created
```

### Authentication Flow

```
1. User enters username
2. Captures face frame
3. System extracts features
4. Compares with stored template using:
   - Euclidean Distance (50% weight)
   - Cosine Similarity (50% weight)
5. Calculates confidence score
6. Authenticates if confidence ≥ 85%
```

### File Encryption Flow

```
1. User uploads file
2. System generates unique encryption key
3. File is encrypted with AES-256
4. Encrypted file is stored on disk
5. Metadata is stored in database
6. File is locked by default
```

### File Unlock Flow

```
1. User clicks unlock button
2. Captures face frame
3. System verifies face matches user
4. If verified, file is unlocked
5. User can download/preview file
6. File is locked again after 5 minutes
```

---

## 📁 Project Structure

```
facesecure/
├── database/
│   ├── __init__.py
│   ├── config.py              # Configuration settings
│   ├── db_connector.py        # MySQL connection pooling
│   └── db_setup.py            # Database initialization
│
├── routes/
│   ├── __init__.py
│   ├── auth.py                # Registration & login
│   ├── files.py               # File operations
│   ├── admin.py               # Admin dashboard
│   └── analytics.py           # Analytics generation
│
├── utils/
│   ├── __init__.py
│   ├── encryption.py          # File encryption/decryption
│   ├── face_recognition.py    # Face detection & verification
│   ├── feature_extraction.py  # Feature algorithms
│   ├── liveness_detection.py  # Anti-spoofing
│   └── quality_assessment.py  # Image quality checks
│
├── templates/
│   ├── base.html              # Base template
│   ├── index.html             # Home page
│   ├── login.html             # Login page
│   ├── register.html          # Registration page
│   ├── dashboard.html         # User dashboard
│   └── admin.html             # Admin dashboard
│
├── static/
│   ├── css/
│   │   └── style.css          # Custom styles
│   ├── js/
│   │   ├── camera.js          # Camera handling
│   │   ├── face_capture.js    # Face capture logic
│   │   ├── face_verify.js     # Face verification
│   │   ├── file_upload.js     # File upload handling
│   │   └── dashboard.js       # Dashboard logic
│   └── img/
│       └── logo.png           # Logo
│
├── uploads/
│   └── encrypted/             # Encrypted files storage
│
├── flask_session/             # Session files
├── logs/                      # Application logs
│
├── app.py                     # Main Flask application
├── run.py                     # Application runner
├── requirements.txt           # Python dependencies
├── QUICKSTART.MD              # Quick start guide
└── README.md                  # This file
```

---

## 🔌 API Documentation

### Authentication Endpoints

#### Register User
```
POST /api/register/enroll
Content-Type: application/json

{
  "username": "john_doe",
  "email": "john@example.com",
  "frames": ["base64_frame_1", "base64_frame_2", ...]
}

Response:
{
  "success": true,
  "message": "Registration successful!",
  "quality_score": "HIGH"
}
```

#### Login
```
POST /api/login/verify
Content-Type: application/json

{
  "username": "john_doe",
  "frame": "base64_frame"
}

Response:
{
  "success": true,
  "message": "Login successful!",
  "confidence": 92.5,
  "redirect": "/dashboard"
}
```

### File Management Endpoints

#### List Files
```
GET /api/files/list

Response:
{
  "success": true,
  "files": [
    {
      "id": 1,
      "original_filename": "document.pdf",
      "file_size": 1048576,
      "file_type": "pdf",
      "is_locked": true,
      "uploaded_at": "2024-10-25T12:00:00"
    }
  ]
}
```

#### Upload File
```
POST /api/files/upload
Content-Type: multipart/form-data

file: <binary_file_data>

Response:
{
  "success": true,
  "message": "File uploaded and encrypted successfully",
  "file_id": 1,
  "filename": "document.pdf"
}
```

#### Unlock File
```
POST /api/files/unlock
Content-Type: application/json

{
  "file_id": 1,
  "frame": "base64_frame"
}

Response:
{
  "success": true,
  "message": "File unlocked successfully",
  "confidence": 91.2
}
```

#### Download File
```
GET /api/files/download/<file_id>

Response: Binary file data
```

---

## 🗄️ Database Schema

### Users Table
```sql
CREATE TABLE users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(50) UNIQUE NOT NULL,
  email VARCHAR(100) UNIQUE NOT NULL,
  face_template MEDIUMBLOB NOT NULL,
  template_hash VARCHAR(128) NOT NULL,
  quality_score ENUM('HIGH', 'MEDIUM', 'LOW'),
  is_active BOOLEAN DEFAULT TRUE,
  is_locked BOOLEAN DEFAULT FALSE,
  locked_until DATETIME NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  last_login DATETIME NULL
);
```

### Files Table
```sql
CREATE TABLE files (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  filename VARCHAR(255) NOT NULL,
  original_filename VARCHAR(255) NOT NULL,
  file_size INT NOT NULL,
  file_type VARCHAR(50) NOT NULL,
  encryption_key TEXT NOT NULL,
  salt VARCHAR(64) NOT NULL,
  is_locked BOOLEAN DEFAULT TRUE,
  uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  last_accessed DATETIME NULL,
  FOREIGN KEY (user_id) REFERENCES users(id)
);
```

### Login Attempts Table
```sql
CREATE TABLE login_attempts (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NULL,
  username VARCHAR(50) NULL,
  success BOOLEAN NOT NULL,
  ip_address VARCHAR(45) NULL,
  confidence_score DECIMAL(5,2) NULL,
  failure_reason VARCHAR(255) NULL,
  attempt_time DATETIME DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id)
);
```

---

## 🔒 Security Features

### Authentication Security
- ✅ **Multi-factor biometric authentication** - Face recognition + liveness detection
- ✅ **Account lockout** - 5 failed attempts lock account for 30 minutes
- ✅ **Session management** - 30-minute session timeout
- ✅ **Rate limiting** - 100 requests per hour per IP

### Encryption Security
- ✅ **AES-256 encryption** - Military-grade file encryption
- ✅ **PBKDF2-HMAC-SHA256** - Secure key derivation
- ✅ **Unique keys per file** - Each file has unique encryption key
- ✅ **Secure deletion** - 3-pass overwrite before deletion

### Face Recognition Security
- ✅ **Liveness detection** - Prevents spoofing with photos/videos
- ✅ **Quality assessment** - Rejects low-quality face images
- ✅ **Multi-frame averaging** - Uses 5 frames for robustness
- ✅ **Confidence thresholds** - Adaptive thresholds based on quality

### Application Security
- ✅ **HTTPS ready** - Secure cookie settings
- ✅ **CSRF protection** - Session-based tokens
- ✅ **XSS prevention** - HTML escaping
- ✅ **SQL injection prevention** - Parameterized queries
- ✅ **Security headers** - X-Content-Type-Options, X-Frame-Options, etc.

---

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
# Flask
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your-secret-key-here

# Database
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your-password
DB_NAME=facesecure_db

# Application
MAX_CONTENT_LENGTH=10485760  # 10MB
SESSION_TIMEOUT=1800         # 30 minutes
```

### Configuration File

Edit `database/config.py` to customize:
- Face detection parameters
- Feature extraction settings
- Authentication thresholds
- Encryption settings
- Logging configuration

---

## 🐛 Troubleshooting

### Common Issues

#### "Module not found"
```bash
# Solution: Install dependencies
pip install -r requirements.txt
```

#### "Database connection failed"
```bash
# Solution: Check MySQL is running and password is correct
mysql -u root -p
# Verify password in database/config.py
```

#### "Port 5000 in use"
```bash
# Solution: Change port in app.py
app.run(port=8000)
```

#### "Camera not working"
```bash
# Solution: Allow camera permission in browser
# Chrome: Settings > Privacy > Camera > Allow
```

#### "Face not detected"
```bash
# Solution: Ensure good lighting and face is clearly visible
# Try moving closer to camera
```

---

## 📊 Analytics Dashboard

View facial features analysis with Streamlit:

```bash
# Install Streamlit
pip install streamlit

# Run dashboard
streamlit run streamlit_face_viewer.py
```

Features:
- View all users
- Analyze single user's facial features
- Compare two users' features
- 9 different visualizations per user
- Export features to file

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

---

## 👨‍💻 Author

**FaceSecure Development Team**

---

## 📞 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check QUICKSTART.MD for quick setup
- Review API documentation above

---

## 🙏 Acknowledgments

- OpenCV for face detection
- Flask for web framework
- Bootstrap for UI framework
- MySQL for database
- All contributors and users

---

## 📈 Roadmap

- [ ] Mobile app (iOS/Android)
- [ ] Multi-factor authentication (MFA)
- [ ] Cloud storage integration
- [ ] Advanced analytics dashboard
- [ ] Biometric template encryption
- [ ] Distributed file storage
- [ ] Real-time collaboration features

---

**Made with ❤️ for secure file management**

Last Updated: October 2024
