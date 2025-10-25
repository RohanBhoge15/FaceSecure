"""
FaceSecure - Main Flask Application
Advanced Face-Based File Security System
"""

from flask import Flask, render_template, session, redirect, url_for, request
from flask_session import Session
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import os
import logging
from logging.handlers import RotatingFileHandler
from datetime import timedelta
from database.config import Config, config
from routes import auth_bp, files_bp, admin_bp
from database import DatabaseConnector

# Initialize Flask app
app = Flask(
    __name__,
    static_folder=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static'),
    template_folder=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'templates')
)

# Load configuration
env = os.environ.get('FLASK_ENV', 'development')
app.config.from_object(config[env])

# Initialize configuration
Config.init_app(app)

# Initialize Flask-Session
Session(app)

# Initialize CORS
CORS(app, supports_credentials=True)

# Initialize rate limiter
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=[Config.SECURITY['rate_limit']],
    storage_uri="memory://"
)

# Setup logging
def setup_logging():
    """Configure application logging"""
    
    # Create logs directory if it doesn't exist
    os.makedirs(os.path.dirname(Config.LOGGING['access_log']), exist_ok=True)
    
    # Set log level
    log_level = getattr(logging, Config.LOGGING['log_level'])
    app.logger.setLevel(log_level)
    
    # Remove default handlers
    app.logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_formatter)
    app.logger.addHandler(console_handler)
    
    # File handler for access logs
    access_handler = RotatingFileHandler(
        Config.LOGGING['access_log'],
        maxBytes=Config.LOGGING['max_bytes'],
        backupCount=Config.LOGGING['backup_count']
    )
    access_handler.setLevel(logging.INFO)
    access_handler.setFormatter(console_formatter)
    app.logger.addHandler(access_handler)
    
    # File handler for error logs
    error_handler = RotatingFileHandler(
        Config.LOGGING['system_log'],
        maxBytes=Config.LOGGING['max_bytes'],
        backupCount=Config.LOGGING['backup_count']
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(console_formatter)
    app.logger.addHandler(error_handler)
    
    app.logger.info("Logging configured successfully")

setup_logging()

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(files_bp)
app.register_blueprint(admin_bp)

app.logger.info("Blueprints registered successfully")


# ==================== MAIN ROUTES ====================

@app.route('/')
def index():
    """Landing page"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')


@app.route('/dashboard')
def dashboard():
    """User dashboard"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login_page'))
    
    # Check if admin
    if session.get('username') == Config.ADMIN['default_username']:
        return redirect(url_for('admin.admin_page'))
    
    return render_template('dashboard.html', username=session.get('username'))


# ==================== ERROR HANDLERS ====================

@app.errorhandler(400)
def bad_request(error):
    """Handle 400 errors"""
    app.logger.warning(f"Bad request: {error}")
    return render_template('index.html'), 400


@app.errorhandler(401)
def unauthorized(error):
    """Handle 401 errors"""
    app.logger.warning(f"Unauthorized access: {error}")
    return redirect(url_for('auth.login_page'))


@app.errorhandler(403)
def forbidden(error):
    """Handle 403 errors"""
    app.logger.warning(f"Forbidden access: {error}")
    return render_template('index.html'), 403


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    app.logger.warning(f"Page not found: {error}")
    return render_template('index.html'), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    app.logger.error(f"Internal server error: {error}")
    return render_template('index.html'), 500


@app.errorhandler(413)
def request_entity_too_large(error):
    """Handle file too large errors"""
    app.logger.warning(f"File too large: {error}")
    return {
        'success': False,
        'message': f'File too large. Maximum size: {Config.MAX_CONTENT_LENGTH / (1024*1024):.0f}MB'
    }, 413


# ==================== TEMPLATE FILTERS ====================

@app.template_filter('datetime')
def format_datetime(value, format='%Y-%m-%d %H:%M:%S'):
    """Format datetime for templates"""
    if value is None:
        return ""
    return value.strftime(format)


@app.template_filter('filesize')
def format_filesize(bytes):
    """Format file size for templates"""
    if bytes is None or bytes == 0:
        return "0 B"
    
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    unit_index = 0
    size = float(bytes)
    
    while size >= 1024.0 and unit_index < len(units) - 1:
        size /= 1024.0
        unit_index += 1
    
    return f"{size:.2f} {units[unit_index]}"


# ==================== CONTEXT PROCESSORS ====================

@app.context_processor
def inject_config():
    """Inject config into all templates"""
    return {
        'app_name': Config.APP_NAME,
        'version': Config.VERSION,
        'current_year': 2024
    }


# ==================== BEFORE/AFTER REQUEST ====================

@app.before_request
def before_request():
    """Execute before each request"""
    # Make session permanent with custom lifetime
    session.permanent = True
    app.permanent_session_lifetime = timedelta(minutes=30)


@app.after_request
def after_request(response):
    """Execute after each request"""
    # Add security headers
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    
    # Log request
    app.logger.info(f"{request.method} {request.path} - {response.status_code}")
    
    return response


# ==================== STARTUP CHECKS ====================

def check_database_connection():
    """Check database connection on startup"""
    try:
        if DatabaseConnector.test_connection():
            app.logger.info("✓ Database connection successful")
            return True
        else:
            app.logger.error("✗ Database connection failed")
            return False
    except Exception as e:
        app.logger.error(f"✗ Database connection error: {e}")
        return False


def check_required_directories():
    """Ensure all required directories exist"""
    directories = [
        Config.UPLOAD_FOLDER,
        Config.SESSION_FILE_DIR,
        Config.ANALYTICS['chart_folder'],
        os.path.dirname(Config.LOGGING['access_log'])
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
    
    app.logger.info("✓ Required directories verified")


def check_haar_cascade():
    """Check if Haar Cascade file exists"""
    import cv2
    
    # Try to load from OpenCV's data
    cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    
    if os.path.exists(cascade_path):
        app.logger.info(f"✓ Haar Cascade found: {cascade_path}")
        return True
    
    # Try config path
    if os.path.exists(Config.HAAR_CASCADE_PATH):
        app.logger.info(f"✓ Haar Cascade found: {Config.HAAR_CASCADE_PATH}")
        return True
    
    app.logger.warning("⚠ Haar Cascade not found. Face detection may not work.")
    return False


def startup_checks():
    """Run all startup checks"""
    app.logger.info("="*60)
    app.logger.info(f"  {Config.APP_NAME} v{Config.VERSION}")
    app.logger.info("="*60)
    
    check_required_directories()
    
    if not check_database_connection():
        app.logger.error("⚠ Database not connected. Please run database setup:")
        app.logger.error("   python database/db_setup.py")
    
    check_haar_cascade()
    
    app.logger.info("="*60)
    app.logger.info(f"  Server starting on http://localhost:5000")
    app.logger.info("="*60)


# ==================== MAIN ====================

if __name__ == '__main__':
    # Run startup checks
    startup_checks()
    
    # Get host and port from environment or use defaults
    host = os.environ.get('FLASK_HOST', '0.0.0.0')
    port = int(os.environ.get('FLASK_PORT', 5000))
    debug = app.config['DEBUG']
    
    # Run the application
    app.run(
        host=host,
        port=port,
        debug=debug,
        threaded=True
    )