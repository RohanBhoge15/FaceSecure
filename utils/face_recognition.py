"""
Face Recognition Module
Handles face detection, enrollment, and authentication
Uses Haar Cascade for detection and custom feature extraction
"""

import cv2
import numpy as np
import os
import hashlib
import base64
from database.config import Config
from utils.feature_extraction import extract_features, average_features, compare_features
from utils.quality_assessment import assess_quality, get_adaptive_threshold, assess_face_region
from utils.liveness_detection import detect_liveness, reset_liveness_detector, get_liveness_summary
import logging

logger = logging.getLogger(__name__)


class FaceRecognition:
    """Face detection and recognition system"""
    
    def __init__(self):
        self.config = Config
        
        # Load Haar Cascade classifier
        self.face_cascade = self._load_haar_cascade()
        
        # Detection parameters
        self.detection_params = Config.FACE_DETECTION
        
    def _load_haar_cascade(self):
        """Load Haar Cascade classifier for face detection"""
        try:
            # Try to load from config path first
            cascade_path = self.config.HAAR_CASCADE_PATH
            
            if os.path.exists(cascade_path):
                cascade = cv2.CascadeClassifier(cascade_path)
                logger.info(f"✓ Loaded Haar Cascade from: {cascade_path}")
                return cascade
            
            # Fall back to OpenCV's built-in cascade
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            cascade = cv2.CascadeClassifier(cascade_path)
            
            if cascade.empty():
                logger.error("✗ Failed to load Haar Cascade classifier")
                return None
            
            logger.info(f"✓ Loaded Haar Cascade from OpenCV: {cascade_path}")
            return cascade
            
        except Exception as e:
            logger.error(f"✗ Error loading Haar Cascade: {e}")
            return None
    
    def detect_face(self, frame):
        """
        Detect face in frame using Haar Cascade
        
        Args:
            frame: BGR image frame
            
        Returns:
            dict with detection results
        """
        try:
            if self.face_cascade is None:
                return {
                    'success': False,
                    'face_detected': False,
                    'message': 'Haar Cascade not loaded',
                    'face_roi': None,
                    'face_image': None
                }
            
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Apply histogram equalization for better detection
            gray = cv2.equalizeHist(gray)
            
            # Detect faces
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=self.detection_params['scale_factor'],
                minNeighbors=self.detection_params['min_neighbors'],
                minSize=self.detection_params['min_size'],
                maxSize=self.detection_params['max_size'],
                flags=self.detection_params['flags']
            )
            
            if len(faces) == 0:
                return {
                    'success': True,
                    'face_detected': False,
                    'message': 'No face detected',
                    'face_roi': None,
                    'face_image': None,
                    'num_faces': 0
                }
            
            if len(faces) > 1:
                return {
                    'success': False,
                    'face_detected': False,
                    'message': f'Multiple faces detected ({len(faces)}). Please ensure only one person is in frame.',
                    'face_roi': None,
                    'face_image': None,
                    'num_faces': len(faces)
                }
            
            # Get the detected face
            x, y, w, h = faces[0]
            
            # Validate face region
            region_assessment = assess_face_region((x, y, w, h))
            
            if not region_assessment['valid']:
                return {
                    'success': False,
                    'face_detected': True,
                    'message': region_assessment['message'],
                    'face_roi': (x, y, w, h),
                    'face_image': None,
                    'num_faces': 1
                }
            
            # Add padding to face region
            padding_percent = Config.FACE_REGION['padding_percent']
            padding_x = int(w * padding_percent)
            padding_y = int(h * padding_percent)
            
            # Calculate padded coordinates
            x_pad = max(0, x - padding_x)
            y_pad = max(0, y - padding_y)
            w_pad = min(frame.shape[1] - x_pad, w + 2 * padding_x)
            h_pad = min(frame.shape[0] - y_pad, h + 2 * padding_y)
            
            # Extract face region
            face_image = gray[y_pad:y_pad+h_pad, x_pad:x_pad+w_pad]
            
            return {
                'success': True,
                'face_detected': True,
                'message': 'Face detected ✓',
                'face_roi': (x, y, w, h),
                'face_roi_padded': (x_pad, y_pad, w_pad, h_pad),
                'face_image': face_image,
                'num_faces': 1
            }
            
        except Exception as e:
            logger.error(f"Error detecting face: {e}")
            return {
                'success': False,
                'face_detected': False,
                'message': f'Detection error: {str(e)}',
                'face_roi': None,
                'face_image': None
            }
    
    def enroll_face(self, frames):
        """
        Enroll face from multiple frames
        
        Args:
            frames: List of BGR image frames (typically 5 frames)
            
        Returns:
            dict with enrollment results
        """
        try:
            feature_list = []
            quality_scores = []
            
            # Process each frame
            for i, frame in enumerate(frames):
                # Detect face
                detection = self.detect_face(frame)
                
                if not detection['face_detected']:
                    logger.warning(f"Frame {i+1}: No face detected")
                    continue
                
                face_image = detection['face_image']
                
                # Assess quality
                quality = assess_quality(face_image)
                
                if not quality['passes_thresholds']:
                    logger.warning(f"Frame {i+1}: Quality too low - {quality['recommendation']}")
                    continue
                
                # Extract features
                features = extract_features(face_image)
                
                if features is None:
                    logger.warning(f"Frame {i+1}: Feature extraction failed")
                    continue
                
                feature_list.append(features)
                quality_scores.append(quality['overall_score'])
            
            # Check if we have enough valid frames
            if len(feature_list) < 3:
                return {
                    'success': False,
                    'message': f'Insufficient valid frames ({len(feature_list)}/5). Please try again with better lighting and positioning.',
                    'template': None,
                    'template_hash': None,
                    'quality_score': 'LOW'
                }
            
            # Average features across frames for robustness
            averaged_features = average_features(feature_list)
            
            # Calculate overall quality score
            avg_quality = np.mean(quality_scores)
            
            if avg_quality >= Config.QUALITY_THRESHOLDS['HIGH']:
                quality_level = 'HIGH'
            elif avg_quality >= Config.QUALITY_THRESHOLDS['MEDIUM']:
                quality_level = 'MEDIUM'
            else:
                quality_level = 'LOW'
            
            # Create template hash for security
            template_hash = self._create_template_hash(averaged_features)
            
            # Convert template to bytes for storage
            template_bytes = averaged_features.tobytes()
            
            return {
                'success': True,
                'message': f'Face enrolled successfully! Quality: {quality_level} ({avg_quality:.1f}/100)',
                'template': template_bytes,
                'template_hash': template_hash,
                'quality_score': quality_level,
                'num_valid_frames': len(feature_list),
                'avg_quality': avg_quality
            }
            
        except Exception as e:
            logger.error(f"Error enrolling face: {e}")
            return {
                'success': False,
                'message': f'Enrollment error: {str(e)}',
                'template': None,
                'template_hash': None,
                'quality_score': 'LOW'
            }
    
    def verify_face(self, frame, stored_template, quality_level='MEDIUM', check_liveness=True):
        """
        Verify face against stored template
        
        Args:
            frame: BGR image frame
            stored_template: Stored feature template (bytes)
            quality_level: Quality level of stored template
            check_liveness: Whether to perform liveness check
            
        Returns:
            dict with verification results
        """
        try:
            # Detect face
            detection = self.detect_face(frame)
            
            if not detection['face_detected']:
                return {
                    'success': False,
                    'authenticated': False,
                    'confidence': 0.0,
                    'message': detection['message'],
                    'liveness': None
                }
            
            face_image = detection['face_image']
            face_roi = detection['face_roi']
            
            # Check liveness if enabled
            liveness_result = None
            if check_liveness:
                liveness_result = detect_liveness(frame, face_roi)
                
                if liveness_result['is_live'] == False:
                    return {
                        'success': False,
                        'authenticated': False,
                        'confidence': 0.0,
                        'message': liveness_result['message'],
                        'liveness': liveness_result
                    }
            
            # Assess quality
            quality = assess_quality(face_image)
            
            if not quality['passes_thresholds']:
                return {
                    'success': False,
                    'authenticated': False,
                    'confidence': 0.0,
                    'message': f'Image quality too low: {quality["recommendation"]}',
                    'quality': quality,
                    'liveness': liveness_result
                }
            
            # Extract features
            current_features = extract_features(face_image)
            
            if current_features is None:
                return {
                    'success': False,
                    'authenticated': False,
                    'confidence': 0.0,
                    'message': 'Feature extraction failed',
                    'liveness': liveness_result
                }
            
            # Convert stored template from bytes to numpy array
            stored_features = np.frombuffer(stored_template, dtype=np.float32)
            
            # Compare features
            comparison = compare_features(current_features, stored_features)
            
            # Get adaptive threshold based on quality
            threshold = get_adaptive_threshold(quality_level)
            
            # Determine if authenticated
            confidence = comparison['combined_confidence']
            authenticated = confidence >= threshold
            
            if authenticated:
                message = f'Authentication successful ✓ (Confidence: {confidence:.1f}%)'
            else:
                message = f'Authentication failed (Confidence: {confidence:.1f}% < {threshold}%)'
            
            return {
                'success': True,
                'authenticated': authenticated,
                'confidence': confidence,
                'message': message,
                'comparison': comparison,
                'quality': quality,
                'liveness': liveness_result,
                'threshold': threshold
            }
            
        except Exception as e:
            logger.error(f"Error verifying face: {e}")
            return {
                'success': False,
                'authenticated': False,
                'confidence': 0.0,
                'message': f'Verification error: {str(e)}',
                'liveness': None
            }
    
    def _create_template_hash(self, features, salt=None):
        """
        Create secure hash of feature template
        
        Args:
            features: Feature vector
            salt: Optional salt (generated if not provided)
            
        Returns:
            str: SHA-256 hash
        """
        if salt is None:
            salt = os.urandom(Config.SECURITY['salt_length'])
        
        # Convert features to bytes
        feature_bytes = features.tobytes()
        
        # Create hash
        hash_obj = hashlib.sha256()
        hash_obj.update(salt)
        hash_obj.update(feature_bytes)
        
        return hash_obj.hexdigest()
    
    def draw_face_rectangle(self, frame, face_roi, color=(128, 0, 255), thickness=3):
        """
        Draw rectangle around detected face with guide overlay
        
        Args:
            frame: BGR image frame
            face_roi: Face region (x, y, w, h)
            color: Rectangle color (BGR)
            thickness: Line thickness
            
        Returns:
            Modified frame with rectangle
        """
        if face_roi is None:
            return frame
        
        x, y, w, h = face_roi
        
        # Draw main rectangle
        cv2.rectangle(frame, (x, y), (x + w, y + h), color, thickness)
        
        # Draw corner markers for better visibility
        corner_length = min(w, h) // 5
        
        # Top-left
        cv2.line(frame, (x, y), (x + corner_length, y), color, thickness + 2)
        cv2.line(frame, (x, y), (x, y + corner_length), color, thickness + 2)
        
        # Top-right
        cv2.line(frame, (x + w, y), (x + w - corner_length, y), color, thickness + 2)
        cv2.line(frame, (x + w, y), (x + w, y + corner_length), color, thickness + 2)
        
        # Bottom-left
        cv2.line(frame, (x, y + h), (x + corner_length, y + h), color, thickness + 2)
        cv2.line(frame, (x, y + h), (x, y + h - corner_length), color, thickness + 2)
        
        # Bottom-right
        cv2.line(frame, (x + w, y + h), (x + w - corner_length, y + h), color, thickness + 2)
        cv2.line(frame, (x + w, y + h), (x + w, y + h - corner_length), color, thickness + 2)
        
        return frame
    
    def draw_guide_overlay(self, frame):
        """
        Draw guide overlay for face positioning
        
        Args:
            frame: BGR image frame
            
        Returns:
            Modified frame with guide
        """
        h, w = frame.shape[:2]
        
        # Calculate guide rectangle (centered, 40% of frame)
        guide_w = int(w * 0.4)
        guide_h = int(h * 0.5)
        guide_x = (w - guide_w) // 2
        guide_y = (h - guide_h) // 2
        
        # Draw guide rectangle (dashed line effect)
        dash_length = 20
        gap_length = 10
        
        color = (255, 255, 255)
        thickness = 2
        
        # Top line
        for i in range(guide_x, guide_x + guide_w, dash_length + gap_length):
            cv2.line(frame, (i, guide_y), (min(i + dash_length, guide_x + guide_w), guide_y), color, thickness)
        
        # Bottom line
        for i in range(guide_x, guide_x + guide_w, dash_length + gap_length):
            cv2.line(frame, (i, guide_y + guide_h), (min(i + dash_length, guide_x + guide_w), guide_y + guide_h), color, thickness)
        
        # Left line
        for i in range(guide_y, guide_y + guide_h, dash_length + gap_length):
            cv2.line(frame, (guide_x, i), (guide_x, min(i + dash_length, guide_y + guide_h)), color, thickness)
        
        # Right line
        for i in range(guide_y, guide_y + guide_h, dash_length + gap_length):
            cv2.line(frame, (guide_x + guide_w, i), (guide_x + guide_w, min(i + dash_length, guide_y + guide_h)), color, thickness)
        
        # Add instruction text
        font = cv2.FONT_HERSHEY_SIMPLEX
        text = "Position your face in the frame"
        text_size = cv2.getTextSize(text, font, 0.7, 2)[0]
        text_x = (w - text_size[0]) // 2
        text_y = guide_y - 20
        
        # Draw text with background
        cv2.rectangle(frame, (text_x - 10, text_y - text_size[1] - 10), 
                     (text_x + text_size[0] + 10, text_y + 10), (0, 0, 0), -1)
        cv2.putText(frame, text, (text_x, text_y), font, 0.7, (255, 255, 255), 2)
        
        return frame


# Singleton instance
face_recognition = FaceRecognition()


def detect_face(frame):
    """Convenience function for face detection"""
    return face_recognition.detect_face(frame)


def enroll_face(frames):
    """Convenience function for face enrollment"""
    return face_recognition.enroll_face(frames)


def verify_face(frame, stored_template, quality_level='MEDIUM', check_liveness=True):
    """Convenience function for face verification"""
    return face_recognition.verify_face(frame, stored_template, quality_level, check_liveness)


def draw_face_rectangle(frame, face_roi, color=(128, 0, 255), thickness=3):
    """Convenience function to draw face rectangle"""
    return face_recognition.draw_face_rectangle(frame, face_roi, color, thickness)


def draw_guide_overlay(frame):
    """Convenience function to draw guide overlay"""
    return face_recognition.draw_guide_overlay(frame)