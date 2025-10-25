
#!/usr/bin/env python3
"""
FaceSecure - Automated Startup Script
Performs pre-flight checks and starts the application
"""

import os
import sys
import subprocess
import time
from pathlib import Path

# ANSI color codes for terminal output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_banner():
    """Print FaceSecure banner"""
    banner = f"""
{Colors.HEADER}{Colors.BOLD}
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   ███████╗ █████╗  ██████╗███████╗███████╗███████╗ ██████╗   ║
║   ██╔════╝██╔══██╗██╔════╝██╔════╝██╔════╝██╔════╝██╔════╝   ║
║   █████╗  ███████║██║     █████╗  ███████╗█████╗  ██║        ║
║   ██╔══╝  ██╔══██║██║     ██╔══╝  ╚════██║██╔══╝  ██║        ║
║   ██║     ██║  ██║╚██████╗███████╗███████║███████╗╚██████╗   ║
║   ╚═╝     ╚═╝  ╚═╝ ╚═════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ║
║                                                               ║
║            Advanced Face-Based File Security System           ║
║                         Version 1.0.0                         ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
{Colors.ENDC}
    """
    print(banner)

def print_step(step_num, total_steps, message):
    """Print a step message"""
    print(f"{Colors.OKCYAN}[{step_num}/{total_steps}]{Colors.ENDC} {message}")

def print_success(message):
    """Print success message"""
    print(f"{Colors.OKGREEN}✓{Colors.ENDC} {message}")

def print_error(message):
    """Print error message"""
    print(f"{Colors.FAIL}✗{Colors.ENDC} {message}")

def print_warning(message):
    """Print warning message"""
    print(f"{Colors.WARNING}⚠{Colors.ENDC} {message}")

def check_python_version():
    """Check if Python version is 3.8 or higher"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        return False, f"Python {version.major}.{version.minor}.{version.micro}"
    return True, f"Python {version.major}.{version.minor}.{version.micro}"

def check_module(module_name):
    """Check if a Python module is installed"""
    try:
        __import__(module_name)
        return True
    except ImportError:
        return False

def check_required_modules():
    """Check all required Python modules"""
    required_modules = {
        'flask': 'Flask',
        'cv2': 'opencv-python',
        'mysql.connector': 'mysql-connector-python',
        'numpy': 'numpy',
        'cryptography': 'cryptography',
        'matplotlib': 'matplotlib',
    }
    
    missing_modules = []
    
    for module, package in required_modules.items():
        if not check_module(module):
            missing_modules.append(package)
    
    return missing_modules

def check_database_connection():
    """Check MySQL database connection"""
    try:
        from database.config import Config
        import mysql.connector
        
        conn = mysql.connector.connect(
            host=Config.DB_CONFIG['host'],
            port=Config.DB_CONFIG['port'],
            user=Config.DB_CONFIG['user'],
            password=Config.DB_CONFIG['password'],
            database=Config.DB_CONFIG['database']
        )
        conn.close()
        return True, "Connected"
    except Exception as e:
        return False, str(e)

def check_directories():
    """Check if all required directories exist"""
    required_dirs = [
        'database',
        'utils',
        'routes',
        'static/css',
        'static/js',
        'static/img',
        'static/charts',
        'templates',
        'uploads/encrypted',
        'logs'
    ]
    
    missing_dirs = []
    
    for directory in required_dirs:
        if not os.path.exists(directory):
            missing_dirs.append(directory)
    
    return missing_dirs

def check_haar_cascade():
    """Check if Haar Cascade file exists"""
    import cv2
    
    # Try OpenCV's built-in path
    cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    
    if os.path.exists(cascade_path):
        return True, cascade_path
    
    # Try config path
    from database.config import Config
    if os.path.exists(Config.HAAR_CASCADE_PATH):
        return True, Config.HAAR_CASCADE_PATH
    
    return False, "Not found"

def create_missing_directories(missing_dirs):
    """Create missing directories"""
    for directory in missing_dirs:
        try:
            os.makedirs(directory, exist_ok=True)
            print_success(f"Created directory: {directory}")
        except Exception as e:
            print_error(f"Failed to create {directory}: {e}")
            return False
    return True

def run_preflight_checks():
    """Run all preflight checks"""
    print_step(1, 3, "Checking system requirements...")
    print()
    
    all_checks_passed = True
    
    # Check Python version
    python_ok, python_version = check_python_version()
    if python_ok:
        print_success(f"Python version: {python_version}")
    else:
        print_error(f"Python version too old: {python_version}")
        print_error("Required: Python 3.8 or higher")
        all_checks_passed = False
    
    # Check required modules
    missing_modules = check_required_modules()
    if not missing_modules:
        print_success("All required Python packages installed")
    else:
        print_error("Missing Python packages:")
        for module in missing_modules:
            print(f"  - {module}")
        print_warning("Install with: pip install -r requirements.txt")
        all_checks_passed = False
    
    # Check directories
    missing_dirs = check_directories()
    if not missing_dirs:
        print_success("All required directories exist")
    else:
        print_warning(f"Creating {len(missing_dirs)} missing directories...")
        if create_missing_directories(missing_dirs):
            print_success("Directories created successfully")
        else:
            all_checks_passed = False
    
    # Check Haar Cascade
    cascade_ok, cascade_info = check_haar_cascade()
    if cascade_ok:
        print_success(f"Haar Cascade: Found")
    else:
        print_warning("Haar Cascade: Will use OpenCV built-in")
    
    # Check database connection
    print()
    print_step(2, 3, "Checking database connection...")
    print()
    
    db_ok, db_message = check_database_connection()
    if db_ok:
        print_success(f"MySQL connection: {db_message}")
    else:
        print_error(f"MySQL connection failed: {db_message}")
        print_warning("Make sure MySQL is running and config.py has correct credentials")
        print_warning("Run 'python database/db_setup.py' to initialize database")
        all_checks_passed = False
    
    return all_checks_passed

def start_application(port=5000):
    """Start the Flask application"""
    print()
    print_step(3, 3, "Starting Flask application...")
    print()
    
    try:
        from app import app
        from database.config import Config
        
        print_success("Application loaded successfully")
        print()
        
        # Print access information
        print(f"{Colors.OKGREEN}{Colors.BOLD}═" * 63)
        print(f"  ✓ FaceSecure is running!")
        print()
        print(f"  {Colors.OKBLUE}Local:{Colors.ENDC}        http://localhost:{port}")
        print(f"  {Colors.OKBLUE}Network:{Colors.ENDC}      http://0.0.0.0:{port}")
        print(f"  {Colors.OKBLUE}Admin Panel:{Colors.ENDC}  http://localhost:{port}/admin")
        print()
        print(f"  {Colors.WARNING}Press Ctrl+C to stop{Colors.ENDC}")
        print(f"{Colors.OKGREEN}═" * 63 + Colors.ENDC)
        print()
        
        # Run the app
        app.run(
            host='0.0.0.0',
            port=port,
            debug=Config.DEBUG,
            threaded=True
        )
        
    except KeyboardInterrupt:
        print()
        print()
        print(f"{Colors.WARNING}Shutting down...{Colors.ENDC}")
        print_success("FaceSecure stopped successfully")
        sys.exit(0)
        
    except Exception as e:
        print()
        print_error(f"Failed to start application: {e}")
        print()
        print(f"{Colors.WARNING}Troubleshooting tips:{Colors.ENDC}")
        print("1. Check if port 5000 is already in use")
        print("2. Verify all dependencies are installed")
        print("3. Check logs in logs/ folder")
        print("4. See SETUP_GUIDE.md for detailed instructions")
        sys.exit(1)

def main():
    """Main entry point"""
    # Clear screen
    os.system('cls' if os.name == 'nt' else 'clear')
    
    # Print banner
    print_banner()
    
    # Run preflight checks
    checks_passed = run_preflight_checks()
    
    if not checks_passed:
        print()
        print(f"{Colors.FAIL}{Colors.BOLD}✗ Pre-flight checks failed!{Colors.ENDC}")
        print()
        print("Please fix the issues above and try again.")
        print(f"See {Colors.OKBLUE}SETUP_GUIDE.md{Colors.ENDC} for detailed instructions.")
        print()
        sys.exit(1)
    
    # All checks passed, start the application
    print()
    print(f"{Colors.OKGREEN}{Colors.BOLD}✓ All pre-flight checks passed!{Colors.ENDC}")
    print()
    
    # Start application
    start_application()

if __name__ == "__main__":
    main()