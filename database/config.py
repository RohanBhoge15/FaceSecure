"""
FaceSecure Configuration File
Centralized configuration for the entire application
"""

import os
from datetime import timedelta

class Config:
    """Base configuration class"""
    
    # ==================== APPLICATION SETTINGS ====================
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'facesecure-super-secret-key-change-in-production-2024'
    APP_NAME = "FaceSecure"
    VERSION = "1.0.0"
    
    # ==================== FLASK SETTINGS ====================
    DEBUG = True
    TESTING = False
    
    # Session Configuration (File-based, no Redis)
    SESSION_TYPE = 'filesystem'
    SESSION_FILE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'flask_session')
    SESSION_PERMANENT = True
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # ==================== DATABASE SETTINGS ====================
    DB_CONFIG = {
        'host': os.environ.get('DB_HOST') or 'localhost',
        'port': int(os.environ.get('DB_PORT') or 3306),
        'user': os.environ.get('DB_USER') or 'root',
        'password': os.environ.get('DB_PASSWORD') or 'Rohan@#5828',  # Set your MySQL password
        'database': os.environ.get('DB_NAME') or 'facesecure_db',
        'charset': 'utf8mb4',
        'autocommit': False,
        'pool_name': 'facesecure_pool',
        'pool_size': 10,
        'pool_reset_session': True
    }
    
    # ==================== FILE UPLOAD SETTINGS ====================
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'uploads', 'encrypted')
    MAX_CONTENT_LENGTH = 10 * 1024 * 1024  # 10MB max file size
    ALLOWED_EXTENSIONS = {'pdf', 'docx', 'txt', 'png', 'jpg', 'jpeg', 'gif'}
    
    # ==================== FACE RECOGNITION SETTINGS ====================
    
    # Haar Cascade Path (OpenCV)
    HAAR_CASCADE_PATH = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'haarcascade_frontalface_default.xml'
    )
    
    # Face Detection Settings
    FACE_DETECTION = {
        'scale_factor': 1.1,        # Image pyramid scale
        'min_neighbors': 5,          # Quality threshold (higher = stricter)
        'min_size': (120, 120),      # Minimum face size in pixels
        'max_size': (400, 400),      # Maximum face size
        'flags': 0                   # Additional flags
    }
    
    # Frame Capture Settings
    CAPTURE_SETTINGS = {
        'num_frames': 5,             # Number of frames to capture
        'capture_duration': 3.0,     # Duration in seconds
        'frame_width': 640,          # Camera frame width
        'frame_height': 480,         # Camera frame height
        'fps': 60,                   # Target FPS
        'jpeg_quality': 95           # JPEG compression quality
    }
    
    # Face Region Settings (for better alignment)
    FACE_REGION = {
        'padding_percent': 0.2,      # 20% padding around detected face
        'min_face_area': 14400,      # Minimum 120x120 pixels
        'aspect_ratio_min': 0.75,    # Minimum aspect ratio
        'aspect_ratio_max': 1.35     # Maximum aspect ratio
    }
    
    # ==================== FEATURE EXTRACTION SETTINGS ====================
    
    # Shi-Tomasi Corner Detection
    SHI_TOMASI = {
        'max_corners': 100,
        'quality_level': 0.01,
        'min_distance': 10,
        'block_size': 7
    }
    
    # Canny Edge Detection
    CANNY_EDGE = {
        'threshold1': 50,
        'threshold2': 150,
        'aperture_size': 3,
        'histogram_bins': 32
    }
    
    # Gabor Filter
    GABOR_FILTERS = {
        'ksize': 21,
        'sigma': 5.0,
        'gamma': 0.5,
        'psi': 0,
        'orientations': [0, 45, 90, 135],  # 4 orientations in degrees
        'lambda': 10.0
    }
    
    # Local Binary Patterns (LBP)
    LBP_SETTINGS = {
        'radius': 3,
        'n_points': 24,
        'method': 'uniform',
        'grid_x': 4,
        'grid_y': 4
    }
    
    # Texture Analysis
    TEXTURE_ANALYSIS = {
        'grid_size': 8,              # Divide face into 8 regions
        'features': ['mean', 'std', 'contrast', 'homogeneity']
    }
    
    # ==================== LIVENESS DETECTION ====================
    
    LIVENESS_DETECTION = {
        'enable': True,
        'optical_flow_threshold': 0.5,    # Minimum movement required
        'min_movement_frames': 3,         # Frames with movement required
        'max_static_frames': 10,          # Max consecutive static frames
        'lk_params': {                    # Lucas-Kanade optical flow
            'winSize': (15, 15),
            'maxLevel': 2,
            'criteria': (3, 10, 0.03)     # cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT
        }
    }
    
    # ==================== QUALITY ASSESSMENT ====================
    
    QUALITY_THRESHOLDS = {
        'min_brightness': 40,         # Minimum average brightness
        'max_brightness': 220,        # Maximum average brightness
        'min_sharpness': 100,         # Laplacian variance threshold
        'min_contrast': 30,           # Minimum standard deviation
        'blur_threshold': 100,        # Blur detection threshold
        
        # Quality Scores
        'HIGH': 90,                   # Excellent quality
        'MEDIUM': 70,                 # Acceptable quality
        'LOW': 50                     # Poor quality (reject)
    }
    
    # ==================== AUTHENTICATION SETTINGS ====================
    
    AUTHENTICATION = {
        'confidence_threshold': 85.0,     # Minimum confidence for authentication (%)
        'euclidean_weight': 0.5,          # Weight for Euclidean distance
        'cosine_weight': 0.5,             # Weight for Cosine similarity
        'max_euclidean_distance': 0.6,    # Maximum allowed Euclidean distance
        'min_cosine_similarity': 0.85,    # Minimum cosine similarity
        
        # Adaptive thresholds based on quality
        'high_quality_threshold': 82.0,
        'medium_quality_threshold': 87.0,
        'low_quality_threshold': 92.0
    }
    
    # ==================== SECURITY SETTINGS ====================
    
    SECURITY = {
        'max_login_attempts': 5,
        'lockout_duration': 1800,         # 30 minutes in seconds
        'password_hash_rounds': 12,       # bcrypt rounds
        'salt_length': 32,                # SHA-256 salt length
        'file_auto_lock_time': 300,       # 5 minutes in seconds
        'rate_limit': '100 per hour',     # API rate limiting
        'session_regenerate': True        # Regenerate session on login
    }
    
    # ==================== ENCRYPTION SETTINGS ====================
    
    ENCRYPTION = {
        'algorithm': 'AES-256',           # Using Fernet (AES-128 in CBC mode)
        'key_derivation': 'PBKDF2-HMAC-SHA256',
        'iterations': 100000,
        'salt_length': 16
    }
    
    # ==================== LOGGING SETTINGS ====================
    
    LOGGING = {
        'access_log': os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs', 'access.log'),
        'security_log': os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs', 'security.log'),
        'system_log': os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'logs', 'system.log'),
        'log_level': 'INFO',
        'max_bytes': 10485760,            # 10MB
        'backup_count': 5
    }
    
    # ==================== ANALYTICS SETTINGS ====================
    
    ANALYTICS = {
        'chart_style': 'seaborn-v0_8-darkgrid',
        'chart_dpi': 100,
        'chart_format': 'png',
        'chart_folder': os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'static', 'charts'),
        'color_palette': ['#6f42c1', '#007bff', '#28a745', '#ffc107', '#dc3545']
    }
    
    # ==================== ADMIN SETTINGS ====================
    
    ADMIN = {
        'default_username': 'admin',
        'default_email': 'admin@facesecure.com',
        'analytics_refresh': 300,         # Refresh every 5 minutes
        'max_users_display': 100,
        'pagination_size': 20
    }
    
    # ==================== PERFORMANCE SETTINGS ====================
    
    PERFORMANCE = {
        'frame_processing_timeout': 0.25,  # 250ms max per frame
        'auth_timeout': 1.5,               # 1.5s max authentication time
        'enable_multithreading': True,
        'worker_threads': 4,
        'cache_templates': True,
        'compress_responses': True
    }
    
    # ==================== PATHS ====================
    
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    STATIC_FOLDER = os.path.join(BASE_DIR, 'static')
    TEMPLATE_FOLDER = os.path.join(BASE_DIR, 'templates')
    
    @staticmethod
    def init_app(app):
        """Initialize application with config"""
        # Create necessary directories
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        os.makedirs(Config.SESSION_FILE_DIR, exist_ok=True)
        os.makedirs(Config.ANALYTICS['chart_folder'], exist_ok=True)
        os.makedirs(os.path.dirname(Config.LOGGING['access_log']), exist_ok=True)
        
        print(f"✓ {Config.APP_NAME} v{Config.VERSION} Configuration Loaded")


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True
    
    # Override with environment variables in production
    SECRET_KEY = os.environ.get('SECRET_KEY')
    

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False


class TestingConfig(Config):
    """Testing configuration"""
    DEBUG = True
    TESTING = True
    DB_CONFIG = Config.DB_CONFIG.copy()
    DB_CONFIG['database'] = 'facesecure_test_db'


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
