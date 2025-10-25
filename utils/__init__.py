"""
Utils Package Initialization
Exports utility functions for face recognition, encryption, and processing
"""

from utils.face_recognition import (
    detect_face,
    enroll_face,
    verify_face,
    draw_face_rectangle,
    draw_guide_overlay,
    reset_liveness_detector
)
from utils.encryption import (
    encrypt_file,
    decrypt_file,
    encrypt_data,
    decrypt_data,
    generate_file_hash,
    secure_delete_file,
    is_allowed_file,
    generate_secure_filename
)
from utils.feature_extraction import extract_features, average_features, compare_features
from utils.liveness_detection import detect_liveness, reset_liveness_detector, get_liveness_summary
from utils.quality_assessment import assess_quality, get_adaptive_threshold, assess_face_region

__all__ = [
    'detect_face',
    'enroll_face',
    'verify_face',
    'draw_face_rectangle',
    'draw_guide_overlay',
    'reset_liveness_detector',
    'encrypt_file',
    'decrypt_file',
    'encrypt_data',
    'decrypt_data',
    'generate_file_hash',
    'secure_delete_file',
    'is_allowed_file',
    'generate_secure_filename',
    'extract_features',
    'average_features',
    'compare_features',
    'detect_liveness',
    'get_liveness_summary',
    'assess_quality',
    'get_adaptive_threshold',
    'assess_face_region'
]
