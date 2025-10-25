"""
Image Quality Assessment Module
Evaluates face image quality for reliable authentication
Checks: brightness, sharpness, contrast, blur detection
"""

import cv2
import numpy as np
from database.config import Config
import logging

logger = logging.getLogger(__name__)


class QualityAssessment:
    """Assess face image quality"""
    
    def __init__(self):
        self.config = Config
        self.thresholds = Config.QUALITY_THRESHOLDS
    
    def assess_quality(self, face_image):
        """
        Comprehensive quality assessment
        
        Args:
            face_image: Grayscale face image (numpy array)
            
        Returns:
            dict with quality metrics and overall score
        """
        try:
            # Calculate individual quality metrics
            brightness = self._check_brightness(face_image)
            sharpness = self._check_sharpness(face_image)
            contrast = self._check_contrast(face_image)
            blur_score = self._check_blur(face_image)
            
            # Calculate overall quality score (0-100)
            quality_score = self._calculate_overall_score(
                brightness, sharpness, contrast, blur_score
            )
            
            # Determine quality level
            if quality_score >= self.thresholds['HIGH']:
                quality_level = 'HIGH'
            elif quality_score >= self.thresholds['MEDIUM']:
                quality_level = 'MEDIUM'
            else:
                quality_level = 'LOW'
            
            # Check if image passes minimum thresholds
            passes_thresholds = self._passes_minimum_thresholds(
                brightness, sharpness, contrast, blur_score
            )
            
            return {
                'brightness': float(brightness['value']),
                'brightness_status': brightness['status'],
                'sharpness': float(sharpness['value']),
                'sharpness_status': sharpness['status'],
                'contrast': float(contrast['value']),
                'contrast_status': contrast['status'],
                'blur_score': float(blur_score['value']),
                'blur_status': blur_score['status'],
                'overall_score': float(quality_score),
                'quality_level': quality_level,
                'passes_thresholds': passes_thresholds,
                'recommendation': self._get_recommendation(quality_level, brightness, sharpness, contrast, blur_score)
            }
            
        except Exception as e:
            logger.error(f"Error in quality assessment: {e}")
            return self._get_default_quality_result()
    
    def _check_brightness(self, face_image):
        """
        Check image brightness
        
        Args:
            face_image: Grayscale face image
            
        Returns:
            dict with brightness value and status
        """
        try:
            # Calculate mean brightness
            mean_brightness = np.mean(face_image)
            
            # Determine status
            if mean_brightness < self.thresholds['min_brightness']:
                status = 'TOO_DARK'
            elif mean_brightness > self.thresholds['max_brightness']:
                status = 'TOO_BRIGHT'
            else:
                status = 'GOOD'
            
            return {
                'value': mean_brightness,
                'status': status
            }
            
        except Exception as e:
            logger.error(f"Error checking brightness: {e}")
            return {'value': 0, 'status': 'ERROR'}
    
    def _check_sharpness(self, face_image):
        """
        Check image sharpness using Laplacian variance
        Higher variance = sharper image
        
        Args:
            face_image: Grayscale face image
            
        Returns:
            dict with sharpness value and status
        """
        try:
            # Calculate Laplacian variance
            laplacian = cv2.Laplacian(face_image, cv2.CV_64F)
            variance = laplacian.var()
            
            # Determine status
            if variance >= self.thresholds['min_sharpness']:
                status = 'SHARP'
            else:
                status = 'BLURRY'
            
            return {
                'value': variance,
                'status': status
            }
            
        except Exception as e:
            logger.error(f"Error checking sharpness: {e}")
            return {'value': 0, 'status': 'ERROR'}
    
    def _check_contrast(self, face_image):
        """
        Check image contrast using standard deviation
        
        Args:
            face_image: Grayscale face image
            
        Returns:
            dict with contrast value and status
        """
        try:
            # Calculate standard deviation as contrast measure
            std_dev = np.std(face_image)
            
            # Determine status
            if std_dev >= self.thresholds['min_contrast']:
                status = 'GOOD'
            else:
                status = 'LOW'
            
            return {
                'value': std_dev,
                'status': status
            }
            
        except Exception as e:
            logger.error(f"Error checking contrast: {e}")
            return {'value': 0, 'status': 'ERROR'}
    
    def _check_blur(self, face_image):
        """
        Detect blur using Laplacian method
        
        Args:
            face_image: Grayscale face image
            
        Returns:
            dict with blur score and status
        """
        try:
            # Calculate Laplacian
            laplacian = cv2.Laplacian(face_image, cv2.CV_64F)
            blur_score = laplacian.var()
            
            # Determine status (higher score = less blur)
            if blur_score >= self.thresholds['blur_threshold']:
                status = 'CLEAR'
            else:
                status = 'BLURRED'
            
            return {
                'value': blur_score,
                'status': status
            }
            
        except Exception as e:
            logger.error(f"Error checking blur: {e}")
            return {'value': 0, 'status': 'ERROR'}
    
    def _calculate_overall_score(self, brightness, sharpness, contrast, blur_score):
        """
        Calculate overall quality score (0-100)
        
        Args:
            brightness, sharpness, contrast, blur_score: Quality metric dicts
            
        Returns:
            Overall quality score
        """
        try:
            score = 0
            
            # Brightness score (25 points max)
            if brightness['status'] == 'GOOD':
                score += 25
            elif brightness['status'] == 'TOO_DARK':
                # Partial credit based on how dark
                darkness_ratio = brightness['value'] / self.thresholds['min_brightness']
                score += max(0, 25 * darkness_ratio)
            elif brightness['status'] == 'TOO_BRIGHT':
                # Partial credit based on how bright
                brightness_ratio = self.thresholds['max_brightness'] / brightness['value']
                score += max(0, 25 * brightness_ratio)
            
            # Sharpness score (30 points max)
            if sharpness['status'] == 'SHARP':
                score += 30
            else:
                # Partial credit
                sharpness_ratio = min(1.0, sharpness['value'] / self.thresholds['min_sharpness'])
                score += 30 * sharpness_ratio
            
            # Contrast score (25 points max)
            if contrast['status'] == 'GOOD':
                score += 25
            else:
                # Partial credit
                contrast_ratio = min(1.0, contrast['value'] / self.thresholds['min_contrast'])
                score += 25 * contrast_ratio
            
            # Blur score (20 points max)
            if blur_score['status'] == 'CLEAR':
                score += 20
            else:
                # Partial credit
                blur_ratio = min(1.0, blur_score['value'] / self.thresholds['blur_threshold'])
                score += 20 * blur_ratio
            
            return min(100, max(0, score))
            
        except Exception as e:
            logger.error(f"Error calculating overall score: {e}")
            return 0
    
    def _passes_minimum_thresholds(self, brightness, sharpness, contrast, blur_score):
        """
        Check if image passes minimum acceptable thresholds
        
        Returns:
            bool
        """
        # Must have acceptable brightness
        if brightness['status'] not in ['GOOD']:
            # Allow slightly dark/bright if other metrics are good
            if brightness['value'] < self.thresholds['min_brightness'] * 0.7:
                return False
            if brightness['value'] > self.thresholds['max_brightness'] * 1.3:
                return False
        
        # Must have minimum sharpness
        if sharpness['value'] < self.thresholds['min_sharpness'] * 0.6:
            return False
        
        # Must have minimum contrast
        if contrast['value'] < self.thresholds['min_contrast'] * 0.5:
            return False
        
        # Must not be too blurred
        if blur_score['value'] < self.thresholds['blur_threshold'] * 0.5:
            return False
        
        return True
    
    def _get_recommendation(self, quality_level, brightness, sharpness, contrast, blur_score):
        """
        Get user-friendly recommendation for improving image quality
        
        Returns:
            str: Recommendation message
        """
        recommendations = []
        
        if brightness['status'] == 'TOO_DARK':
            recommendations.append("Increase lighting")
        elif brightness['status'] == 'TOO_BRIGHT':
            recommendations.append("Reduce lighting or move away from direct light")
        
        if sharpness['status'] == 'BLURRY':
            recommendations.append("Hold camera steady and ensure focus")
        
        if contrast['status'] == 'LOW':
            recommendations.append("Improve lighting contrast")
        
        if blur_score['status'] == 'BLURRED':
            recommendations.append("Keep still and avoid movement")
        
        if not recommendations:
            if quality_level == 'HIGH':
                return "Excellent image quality! ✓"
            elif quality_level == 'MEDIUM':
                return "Good image quality ✓"
            else:
                return "Acceptable quality"
        
        return " • ".join(recommendations)
    
    def _get_default_quality_result(self):
        """Return default quality result in case of error"""
        return {
            'brightness': 0,
            'brightness_status': 'ERROR',
            'sharpness': 0,
            'sharpness_status': 'ERROR',
            'contrast': 0,
            'contrast_status': 'ERROR',
            'blur_score': 0,
            'blur_status': 'ERROR',
            'overall_score': 0,
            'quality_level': 'LOW',
            'passes_thresholds': False,
            'recommendation': 'Error assessing quality. Please try again.'
        }
    
    def get_adaptive_threshold(self, quality_level):
        """
        Get adaptive authentication threshold based on quality
        Higher quality = more lenient threshold
        
        Args:
            quality_level: 'HIGH', 'MEDIUM', or 'LOW'
            
        Returns:
            float: Confidence threshold for authentication
        """
        if quality_level == 'HIGH':
            return Config.AUTHENTICATION['high_quality_threshold']
        elif quality_level == 'MEDIUM':
            return Config.AUTHENTICATION['medium_quality_threshold']
        else:
            return Config.AUTHENTICATION['low_quality_threshold']
    
    def assess_face_region(self, face_roi):
        """
        Assess if detected face region is valid
        
        Args:
            face_roi: Face region coordinates (x, y, w, h)
            
        Returns:
            dict with validation results
        """
        try:
            x, y, w, h = face_roi
            
            # Check minimum size
            area = w * h
            min_area = Config.FACE_REGION['min_face_area']
            
            # Check aspect ratio
            aspect_ratio = w / h if h > 0 else 0
            min_ratio = Config.FACE_REGION['aspect_ratio_min']
            max_ratio = Config.FACE_REGION['aspect_ratio_max']
            
            # Validate
            size_valid = area >= min_area
            ratio_valid = min_ratio <= aspect_ratio <= max_ratio
            
            return {
                'valid': size_valid and ratio_valid,
                'area': area,
                'aspect_ratio': aspect_ratio,
                'size_valid': size_valid,
                'ratio_valid': ratio_valid,
                'message': self._get_face_region_message(size_valid, ratio_valid)
            }
            
        except Exception as e:
            logger.error(f"Error assessing face region: {e}")
            return {
                'valid': False,
                'message': 'Error validating face region'
            }
    
    def _get_face_region_message(self, size_valid, ratio_valid):
        """Get message for face region validation"""
        if size_valid and ratio_valid:
            return "Face region valid ✓"
        elif not size_valid:
            return "Face too small - move closer to camera"
        elif not ratio_valid:
            return "Face angle incorrect - face camera directly"
        else:
            return "Invalid face region"


# Singleton instance
quality_assessor = QualityAssessment()


def assess_quality(face_image):
    """Convenience function to assess image quality"""
    return quality_assessor.assess_quality(face_image)


def get_adaptive_threshold(quality_level):
    """Convenience function to get adaptive threshold"""
    return quality_assessor.get_adaptive_threshold(quality_level)


def assess_face_region(face_roi):
    """Convenience function to assess face region"""
    return quality_assessor.assess_face_region(face_roi)