"""
Liveness Detection Module
Detects real faces vs. spoofing attacks (photos, videos, masks)
Uses optical flow to detect natural facial movements
"""

import cv2
import numpy as np
from database.config import Config
import logging

logger = logging.getLogger(__name__)


class LivenessDetector:
    """Detect liveness using optical flow and motion analysis"""
    
    def __init__(self):
        self.config = Config
        self.liveness_config = Config.LIVENESS_DETECTION
        
        # Store previous frame for optical flow
        self.prev_frame = None
        self.prev_gray = None
        self.prev_points = None
        
        # Movement tracking
        self.movement_frames = 0
        self.static_frames = 0
        self.total_movement = 0
        
        # Lucas-Kanade optical flow parameters
        self.lk_params = dict(
            winSize=self.liveness_config['lk_params']['winSize'],
            maxLevel=self.liveness_config['lk_params']['maxLevel'],
            criteria=(
                cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT,
                self.liveness_config['lk_params']['criteria'][1],
                self.liveness_config['lk_params']['criteria'][2]
            )
        )
        
        # Feature detection parameters for tracking
        self.feature_params = dict(
            maxCorners=30,
            qualityLevel=0.01,
            minDistance=10,
            blockSize=7
        )
    
    def reset(self):
        """Reset detector state"""
        self.prev_frame = None
        self.prev_gray = None
        self.prev_points = None
        self.movement_frames = 0
        self.static_frames = 0
        self.total_movement = 0
    
    def detect_liveness(self, frame, face_roi=None):
        """
        Detect liveness in current frame
        
        Args:
            frame: Current BGR frame
            face_roi: Optional face region (x, y, w, h) to focus on
            
        Returns:
            dict with liveness detection results
        """
        if not self.liveness_config['enable']:
            return {
                'is_live': True,
                'confidence': 100.0,
                'movement_detected': True,
                'message': 'Liveness detection disabled'
            }
        
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Focus on face region if provided
            if face_roi is not None:
                x, y, w, h = face_roi
                # Add padding
                padding = int(w * 0.1)
                x = max(0, x - padding)
                y = max(0, y - padding)
                w = min(frame.shape[1] - x, w + 2 * padding)
                h = min(frame.shape[0] - y, h + 2 * padding)
                
                gray_roi = gray[y:y+h, x:x+w]
            else:
                gray_roi = gray
            
            # First frame - initialize
            if self.prev_gray is None:
                self.prev_gray = gray_roi.copy()
                self.prev_points = cv2.goodFeaturesToTrack(
                    gray_roi,
                    mask=None,
                    **self.feature_params
                )
                return {
                    'is_live': None,
                    'confidence': 0.0,
                    'movement_detected': False,
                    'message': 'Initializing...'
                }
            
            # Detect features in current frame if we don't have previous points
            if self.prev_points is None or len(self.prev_points) < 10:
                self.prev_points = cv2.goodFeaturesToTrack(
                    self.prev_gray,
                    mask=None,
                    **self.feature_params
                )
            
            if self.prev_points is None or len(self.prev_points) < 5:
                # Not enough features to track
                self.prev_gray = gray_roi.copy()
                return {
                    'is_live': None,
                    'confidence': 0.0,
                    'movement_detected': False,
                    'message': 'Insufficient features'
                }
            
            # Calculate optical flow
            next_points, status, error = cv2.calcOpticalFlowPyrLK(
                self.prev_gray,
                gray_roi,
                self.prev_points,
                None,
                **self.lk_params
            )
            
            if next_points is None or status is None:
                self.prev_gray = gray_roi.copy()
                self.prev_points = None
                return {
                    'is_live': None,
                    'confidence': 0.0,
                    'movement_detected': False,
                    'message': 'Optical flow failed'
                }
            
            # Select good points
            good_new = next_points[status == 1]
            good_old = self.prev_points[status == 1]
            
            if len(good_new) < 5:
                self.prev_gray = gray_roi.copy()
                self.prev_points = None
                return {
                    'is_live': None,
                    'confidence': 0.0,
                    'movement_detected': False,
                    'message': 'Tracking lost'
                }
            
            # Calculate movement
            movement = self._calculate_movement(good_old, good_new)
            
            # Update tracking
            self.prev_gray = gray_roi.copy()
            self.prev_points = good_new.reshape(-1, 1, 2)
            
            # Analyze movement for liveness
            result = self._analyze_movement(movement)
            
            return result
            
        except Exception as e:
            logger.error(f"Error in liveness detection: {e}")
            self.reset()
            return {
                'is_live': None,
                'confidence': 0.0,
                'movement_detected': False,
                'message': f'Error: {str(e)}'
            }
    
    def _calculate_movement(self, old_points, new_points):
        """
        Calculate movement magnitude from optical flow
        
        Args:
            old_points: Previous point positions
            new_points: New point positions
            
        Returns:
            dict with movement metrics
        """
        # Calculate displacement vectors
        displacement = new_points - old_points
        
        # Calculate magnitudes
        magnitudes = np.sqrt(displacement[:, 0]**2 + displacement[:, 1]**2)
        
        # Calculate statistics
        mean_movement = np.mean(magnitudes)
        max_movement = np.max(magnitudes)
        std_movement = np.std(magnitudes)
        
        # Calculate flow consistency (lower std = more consistent movement)
        consistency = 1.0 / (1.0 + std_movement)
        
        return {
            'mean': mean_movement,
            'max': max_movement,
            'std': std_movement,
            'consistency': consistency,
            'num_points': len(magnitudes)
        }
    
    def _analyze_movement(self, movement):
        """
        Analyze movement to determine liveness
        
        Args:
            movement: Movement metrics dict
            
        Returns:
            dict with liveness results
        """
        threshold = self.liveness_config['optical_flow_threshold']
        min_movement_frames = self.liveness_config['min_movement_frames']
        max_static_frames = self.liveness_config['max_static_frames']
        
        # Check if movement detected
        if movement['mean'] > threshold:
            self.movement_frames += 1
            self.static_frames = 0
            self.total_movement += movement['mean']
            movement_detected = True
        else:
            self.static_frames += 1
            movement_detected = False
        
        # Calculate confidence based on movement history
        confidence = self._calculate_liveness_confidence(
            movement,
            movement_detected
        )
        
        # Determine if live
        is_live = None
        message = ""
        
        if self.movement_frames >= min_movement_frames:
            is_live = True
            message = f"Live person detected ✓ (confidence: {confidence:.1f}%)"
        elif self.static_frames > max_static_frames:
            is_live = False
            message = "No movement - possible spoof attack"
        else:
            is_live = None
            message = f"Detecting movement... ({self.movement_frames}/{min_movement_frames})"
        
        return {
            'is_live': is_live,
            'confidence': confidence,
            'movement_detected': movement_detected,
            'movement_frames': self.movement_frames,
            'static_frames': self.static_frames,
            'mean_movement': movement['mean'],
            'consistency': movement['consistency'],
            'message': message
        }
    
    def _calculate_liveness_confidence(self, movement, movement_detected):
        """
        Calculate confidence score for liveness (0-100)
        
        Args:
            movement: Movement metrics
            movement_detected: Boolean if movement was detected
            
        Returns:
            float: Confidence score
        """
        confidence = 0.0
        
        # Base confidence from movement frames
        if self.movement_frames > 0:
            confidence += min(50, self.movement_frames * 10)
        
        # Add confidence for consistent movement
        if movement_detected:
            confidence += movement['consistency'] * 30
        
        # Add confidence based on movement magnitude
        if movement['mean'] > self.liveness_config['optical_flow_threshold']:
            magnitude_score = min(20, movement['mean'] * 10)
            confidence += magnitude_score
        
        # Penalize excessive static frames
        if self.static_frames > 3:
            confidence -= self.static_frames * 5
        
        # Ensure confidence is in [0, 100]
        confidence = max(0, min(100, confidence))
        
        return confidence
    
    def check_blink_detection(self, face_image, landmarks=None):
        """
        Optional: Detect eye blinks for enhanced liveness
        (Requires facial landmarks - can be implemented with dlib alternative)
        
        Args:
            face_image: Face image
            landmarks: Facial landmarks (if available)
            
        Returns:
            dict with blink detection results
        """
        # Placeholder for future enhancement
        # Can be implemented using eye aspect ratio (EAR) with OpenCV
        return {
            'blink_detected': None,
            'message': 'Blink detection not implemented'
        }
    
    def detect_screen_moire(self, frame):
        """
        Detect moiré patterns that appear when photographing screens
        
        Args:
            frame: BGR frame
            
        Returns:
            dict with moiré detection results
        """
        try:
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Apply FFT to detect periodic patterns
            f_transform = np.fft.fft2(gray)
            f_shift = np.fft.fftshift(f_transform)
            magnitude = np.abs(f_shift)
            
            # Look for high frequency components (characteristic of moiré)
            h, w = magnitude.shape
            center_h, center_w = h // 2, w // 2
            
            # Sample high frequency region
            mask = np.zeros((h, w), dtype=np.uint8)
            cv2.circle(mask, (center_w, center_h), min(h, w) // 4, 1, -1)
            high_freq = magnitude * (1 - mask)
            
            # Calculate high frequency energy
            hf_energy = np.sum(high_freq) / np.sum(magnitude)
            
            # Threshold for moiré detection
            moire_detected = hf_energy > 0.15
            
            return {
                'moire_detected': moire_detected,
                'hf_energy': float(hf_energy),
                'message': 'Screen detected - possible spoof' if moire_detected else 'No screen patterns'
            }
            
        except Exception as e:
            logger.error(f"Error in moiré detection: {e}")
            return {
                'moire_detected': False,
                'hf_energy': 0.0,
                'message': 'Moiré detection failed'
            }
    
    def get_liveness_summary(self):
        """
        Get summary of liveness detection session
        
        Returns:
            dict with summary statistics
        """
        return {
            'total_movement_frames': self.movement_frames,
            'total_static_frames': self.static_frames,
            'total_movement': self.total_movement,
            'avg_movement': self.total_movement / max(1, self.movement_frames),
            'is_likely_live': self.movement_frames >= self.liveness_config['min_movement_frames']
        }


# Singleton instance
liveness_detector = LivenessDetector()


def detect_liveness(frame, face_roi=None):
    """Convenience function for liveness detection"""
    return liveness_detector.detect_liveness(frame, face_roi)


def reset_liveness_detector():
    """Reset the liveness detector"""
    liveness_detector.reset()


def get_liveness_summary():
    """Get liveness detection summary"""
    return liveness_detector.get_liveness_summary()


def detect_screen_moire(frame):
    """Convenience function for moiré detection"""
    return liveness_detector.detect_screen_moire(frame)