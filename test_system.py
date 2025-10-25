#!/usr/bin/env python3
"""
Comprehensive FaceSecure System Health Check
Tests all components and validates system readiness
"""

import sys
import os
import subprocess
from datetime import datetime

# Color codes for terminal output
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
BLUE = '\033[94m'
RESET = '\033[0m'
BOLD = '\033[1m'

class SystemHealthCheck:
    """Comprehensive system health checker"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.results = []
    
    def print_header(self, text):
        """Print section header"""
        print(f"\n{BOLD}{BLUE}{'='*70}{RESET}")
        print(f"{BOLD}{BLUE}{text:^70}{RESET}")
        print(f"{BOLD}{BLUE}{'='*70}{RESET}\n")
    
    def print_test(self, name, status, message="", details=""):
        """Print test result"""
        if status == "PASS":
            symbol = f"{GREEN}✓{RESET}"
            self.passed += 1
        elif status == "FAIL":
            symbol = f"{RED}✗{RESET}"
            self.failed += 1
        else:  # WARN
            symbol = f"{YELLOW}⚠{RESET}"
            self.warnings += 1
        
        print(f"{symbol} {name}")
        if message:
            print(f"  {message}")
        if details:
            for detail in details.split('\n'):
                if detail:
                    print(f"    {detail}")
        
        self.results.append((name, status, message))
    
    def test_python_version(self):
        """Test Python version"""
        self.print_header("1. PYTHON ENVIRONMENT")
        
        version = sys.version_info
        if version.major >= 3 and version.minor >= 8:
            self.print_test(
                "Python Version",
                "PASS",
                f"Python {version.major}.{version.minor}.{version.micro} detected"
            )
        else:
            self.print_test(
                "Python Version",
                "FAIL",
                f"Python 3.8+ required, found {version.major}.{version.minor}"
            )
    
    def test_imports(self):
        """Test all critical imports"""
        self.print_header("2. IMPORT TESTS")
        
        imports_to_test = [
            ("Flask", "flask"),
            ("MySQL Connector", "mysql.connector"),
            ("OpenCV", "cv2"),
            ("NumPy", "numpy"),
            ("Cryptography", "cryptography"),
            ("Bcrypt", "bcrypt"),
            ("Pillow", "PIL"),
            ("Scikit-learn", "sklearn"),
            ("Matplotlib", "matplotlib"),
            ("Pandas", "pandas"),
        ]
        
        for name, module in imports_to_test:
            try:
                __import__(module)
                self.print_test(f"Import {name}", "PASS", f"Module '{module}' available")
            except ImportError as e:
                self.print_test(f"Import {name}", "FAIL", f"Module '{module}' not found: {e}")
    
    def test_project_imports(self):
        """Test project-specific imports"""
        self.print_header("3. PROJECT IMPORTS")
        
        project_imports = [
            ("Config", "from database.config import Config"),
            ("DatabaseConnector", "from database.db_connector import DatabaseConnector"),
            ("Face Recognition", "from utils.face_recognition import detect_face, enroll_face, verify_face"),
            ("Encryption", "from utils.encryption import encrypt_file, decrypt_file"),
            ("Quality Assessment", "from utils.quality_assessment import assess_quality"),
            ("Liveness Detection", "from utils.liveness_detection import detect_liveness"),
            ("Auth Routes", "from routes.auth import auth_bp"),
            ("File Routes", "from routes.files import files_bp"),
            ("Admin Routes", "from routes.admin import admin_bp"),
            ("Flask App", "from app import app"),
        ]
        
        for name, import_stmt in project_imports:
            try:
                exec(import_stmt)
                self.print_test(f"Import {name}", "PASS", f"Successfully imported")
            except Exception as e:
                self.print_test(f"Import {name}", "FAIL", f"Import failed: {str(e)[:100]}")
    
    def test_directories(self):
        """Test required directories"""
        self.print_header("4. DIRECTORY STRUCTURE")
        
        required_dirs = [
            ("uploads", "uploads/"),
            ("uploads/encrypted", "uploads/encrypted/"),
            ("flask_session", "flask_session/"),
            ("static", "static/"),
            ("templates", "templates/"),
            ("database", "database/"),
            ("routes", "routes/"),
            ("utils", "utils/"),
        ]
        
        for name, path in required_dirs:
            if os.path.isdir(path):
                self.print_test(f"Directory {name}", "PASS", f"Path: {os.path.abspath(path)}")
            else:
                self.print_test(f"Directory {name}", "FAIL", f"Directory not found: {path}")
    
    def test_files(self):
        """Test required files"""
        self.print_header("5. REQUIRED FILES")
        
        required_files = [
            ("app.py", "app.py"),
            ("run.py", "run.py"),
            ("requirements.txt", "requirements.txt"),
            ("Config", "database/config.py"),
            ("DB Connector", "database/db_connector.py"),
            ("DB Setup", "database/db_setup.py"),
            ("Auth Routes", "routes/auth.py"),
            ("File Routes", "routes/files.py"),
            ("Admin Routes", "routes/admin.py"),
            ("Face Recognition", "utils/face_recognition.py"),
            ("Encryption", "utils/encryption.py"),
        ]
        
        for name, path in required_files:
            if os.path.isfile(path):
                size = os.path.getsize(path)
                self.print_test(f"File {name}", "PASS", f"Size: {size} bytes")
            else:
                self.print_test(f"File {name}", "FAIL", f"File not found: {path}")
    
    def test_configuration(self):
        """Test configuration"""
        self.print_header("6. CONFIGURATION")
        
        try:
            from database.config import Config
            
            # Test database config
            db_config = Config.DB_CONFIG
            if db_config.get('host') and db_config.get('user') and db_config.get('database'):
                self.print_test(
                    "Database Config",
                    "PASS",
                    f"Host: {db_config['host']}, User: {db_config['user']}, DB: {db_config['database']}"
                )
            else:
                self.print_test("Database Config", "FAIL", "Missing required database config")
            
            # Test upload folder
            if Config.UPLOAD_FOLDER:
                self.print_test(
                    "Upload Folder Config",
                    "PASS",
                    f"Path: {Config.UPLOAD_FOLDER}"
                )
            
            # Test max content length
            if Config.MAX_CONTENT_LENGTH:
                max_mb = Config.MAX_CONTENT_LENGTH / (1024 * 1024)
                self.print_test(
                    "Max File Size",
                    "PASS",
                    f"Limit: {max_mb:.0f}MB"
                )
            
            # Test security settings
            if Config.SECURITY:
                self.print_test(
                    "Security Config",
                    "PASS",
                    f"Max attempts: {Config.SECURITY.get('max_login_attempts')}, Lockout: {Config.SECURITY.get('lockout_duration')}s"
                )
            
        except Exception as e:
            self.print_test("Configuration", "FAIL", f"Config error: {str(e)[:100]}")
    
    def test_database_connection(self):
        """Test database connection"""
        self.print_header("7. DATABASE CONNECTION")
        
        try:
            from database.db_connector import DatabaseConnector
            
            if DatabaseConnector.test_connection():
                self.print_test(
                    "Database Connection",
                    "PASS",
                    "Successfully connected to MySQL database"
                )
            else:
                self.print_test(
                    "Database Connection",
                    "FAIL",
                    "Connection test returned False"
                )
        except Exception as e:
            self.print_test(
                "Database Connection",
                "FAIL",
                f"Connection error: {str(e)[:100]}"
            )
    
    def test_face_recognition(self):
        """Test face recognition module"""
        self.print_header("8. FACE RECOGNITION MODULE")
        
        try:
            from utils.face_recognition import FaceRecognition
            import cv2
            
            fr = FaceRecognition()
            
            if fr.face_cascade is not None:
                self.print_test(
                    "Haar Cascade Classifier",
                    "PASS",
                    "Face cascade loaded successfully"
                )
            else:
                self.print_test(
                    "Haar Cascade Classifier",
                    "FAIL",
                    "Failed to load Haar Cascade"
                )
            
            # Test detection parameters
            if fr.detection_params:
                self.print_test(
                    "Detection Parameters",
                    "PASS",
                    f"Scale: {fr.detection_params['scale_factor']}, Neighbors: {fr.detection_params['min_neighbors']}"
                )
            
        except Exception as e:
            self.print_test(
                "Face Recognition Module",
                "FAIL",
                f"Error: {str(e)[:100]}"
            )
    
    def test_encryption(self):
        """Test encryption module"""
        self.print_header("9. ENCRYPTION MODULE")
        
        try:
            from utils.encryption import FileEncryption
            
            fe = FileEncryption()
            
            # Test key generation
            key, salt = fe.generate_key()
            if key and salt:
                self.print_test(
                    "Key Generation",
                    "PASS",
                    f"Generated key and salt successfully"
                )
            else:
                self.print_test(
                    "Key Generation",
                    "FAIL",
                    "Failed to generate encryption key"
                )
            
            # Test data encryption/decryption
            test_data = b"Test encryption data"
            encrypted = fe.encrypt_data(test_data, key)
            
            if encrypted['success']:
                self.print_test(
                    "Data Encryption",
                    "PASS",
                    "Successfully encrypted test data"
                )
                
                # Test decryption
                decrypted = fe.decrypt_data(encrypted['encrypted_data'], key)
                if decrypted['success'] and decrypted['decrypted_data'] == test_data:
                    self.print_test(
                        "Data Decryption",
                        "PASS",
                        "Successfully decrypted test data"
                    )
                else:
                    self.print_test(
                        "Data Decryption",
                        "FAIL",
                        "Decrypted data doesn't match original"
                    )
            else:
                self.print_test(
                    "Data Encryption",
                    "FAIL",
                    "Encryption failed"
                )
            
        except Exception as e:
            self.print_test(
                "Encryption Module",
                "FAIL",
                f"Error: {str(e)[:100]}"
            )
    
    def test_quality_assessment(self):
        """Test quality assessment module"""
        self.print_header("10. QUALITY ASSESSMENT MODULE")
        
        try:
            from utils.quality_assessment import assess_quality
            import numpy as np
            import cv2
            
            # Create a test image
            test_image = np.random.randint(0, 256, (480, 640), dtype=np.uint8)
            
            quality = assess_quality(test_image)
            
            if quality and 'overall_score' in quality:
                self.print_test(
                    "Quality Assessment",
                    "PASS",
                    f"Quality score: {quality['overall_score']:.1f}/100"
                )
            else:
                self.print_test(
                    "Quality Assessment",
                    "FAIL",
                    "Quality assessment returned invalid result"
                )
            
        except Exception as e:
            self.print_test(
                "Quality Assessment Module",
                "FAIL",
                f"Error: {str(e)[:100]}"
            )
    
    def test_flask_app(self):
        """Test Flask app configuration"""
        self.print_header("11. FLASK APPLICATION")
        
        try:
            from app import app
            
            if app:
                self.print_test(
                    "Flask App Instance",
                    "PASS",
                    "Flask app created successfully"
                )
                
                # Check blueprints
                if app.blueprints:
                    blueprint_names = ", ".join(app.blueprints.keys())
                    self.print_test(
                        "Blueprints Registered",
                        "PASS",
                        f"Blueprints: {blueprint_names}"
                    )
                else:
                    self.print_test(
                        "Blueprints Registered",
                        "WARN",
                        "No blueprints registered"
                    )
                
                # Check routes
                if app.url_map:
                    route_count = len(app.url_map._rules)
                    self.print_test(
                        "Routes Registered",
                        "PASS",
                        f"Total routes: {route_count}"
                    )
            
        except Exception as e:
            self.print_test(
                "Flask Application",
                "FAIL",
                f"Error: {str(e)[:100]}"
            )
    
    def test_permissions(self):
        """Test file permissions"""
        self.print_header("12. FILE PERMISSIONS")
        
        try:
            # Test write permission to uploads
            test_file = os.path.join("uploads", ".write_test")
            try:
                with open(test_file, 'w') as f:
                    f.write("test")
                os.remove(test_file)
                self.print_test(
                    "Write Permission (uploads/)",
                    "PASS",
                    "Can write to uploads directory"
                )
            except:
                self.print_test(
                    "Write Permission (uploads/)",
                    "FAIL",
                    "Cannot write to uploads directory"
                )
            
            # Test write permission to flask_session
            test_file = os.path.join("flask_session", ".write_test")
            try:
                with open(test_file, 'w') as f:
                    f.write("test")
                os.remove(test_file)
                self.print_test(
                    "Write Permission (flask_session/)",
                    "PASS",
                    "Can write to flask_session directory"
                )
            except:
                self.print_test(
                    "Write Permission (flask_session/)",
                    "FAIL",
                    "Cannot write to flask_session directory"
                )
            
        except Exception as e:
            self.print_test(
                "File Permissions",
                "FAIL",
                f"Error: {str(e)[:100]}"
            )
    
    def print_summary(self):
        """Print test summary"""
        self.print_header("TEST SUMMARY")
        
        total = self.passed + self.failed + self.warnings
        
        print(f"{GREEN}✓ Passed:  {self.passed}/{total}{RESET}")
        print(f"{RED}✗ Failed:  {self.failed}/{total}{RESET}")
        print(f"{YELLOW}⚠ Warnings: {self.warnings}/{total}{RESET}")
        
        print(f"\n{BOLD}Overall Status:{RESET}")
        
        if self.failed == 0:
            print(f"{GREEN}{BOLD}✓ SYSTEM READY - All critical tests passed!{RESET}")
            return True
        else:
            print(f"{RED}{BOLD}✗ SYSTEM NOT READY - {self.failed} critical test(s) failed{RESET}")
            return False
    
    def run_all_tests(self):
        """Run all tests"""
        print(f"\n{BOLD}{BLUE}FaceSecure System Health Check{RESET}")
        print(f"{BOLD}{BLUE}Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{RESET}\n")
        
        self.test_python_version()
        self.test_imports()
        self.test_project_imports()
        self.test_directories()
        self.test_files()
        self.test_configuration()
        self.test_database_connection()
        self.test_face_recognition()
        self.test_encryption()
        self.test_quality_assessment()
        self.test_flask_app()
        self.test_permissions()
        
        success = self.print_summary()
        
        print(f"\n{BOLD}{BLUE}Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{RESET}\n")
        
        return success


if __name__ == "__main__":
    checker = SystemHealthCheck()
    success = checker.run_all_tests()
    
    sys.exit(0 if success else 1)
