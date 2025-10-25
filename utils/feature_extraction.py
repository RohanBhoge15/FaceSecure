"""
Feature Extraction Module
Extracts facial features using multiple Computer Vision techniques:
- Shi-Tomasi Corner Detection
- Canny Edge Histogram
- Gabor Filters
- Local Binary Patterns (LBP)
- Texture Analysis
"""

import cv2
import numpy as np
from skimage.feature import local_binary_pattern
from database.config import Config
import logging

logger = logging.getLogger(__name__)


class FeatureExtractor:
    """Extract facial features from face images"""
    
    def __init__(self):
        self.config = Config
        
    def extract_all_features(self, face_image):
        """
        Extract all features from a face image
        
        Args:
            face_image: Grayscale face image (numpy array)
            
        Returns:
            numpy array of combined features (164 dimensions)
        """
        try:
            # Resize face to standard size for consistency
            face_resized = cv2.resize(face_image, (128, 128))
            
            # Extract individual features
            shi_tomasi_features = self._extract_shi_tomasi(face_resized)      # 100 features
            canny_features = self._extract_canny_histogram(face_resized)       # 32 features
            gabor_features = self._extract_gabor_features(face_resized)        # 8 features
            lbp_features = self._extract_lbp_features(face_resized)            # 16 features
            texture_features = self._extract_texture_features(face_resized)    # 8 features
            
            # Combine all features
            combined_features = np.concatenate([
                shi_tomasi_features,
                canny_features,
                gabor_features,
                lbp_features,
                texture_features
            ])
            
            # Normalize to [0, 1] range
            if np.std(combined_features) > 0:
                combined_features = (combined_features - np.mean(combined_features)) / (np.std(combined_features) + 1e-8)
            
            return combined_features.astype(np.float32)
            
        except Exception as e:
            logger.error(f"Error extracting features: {e}")
            return None
    
    def _extract_shi_tomasi(self, face_image):
        """
        Extract Shi-Tomasi corner features
        
        Args:
            face_image: Grayscale face image
            
        Returns:
            numpy array of 100 corner coordinates (flattened x,y pairs)
        """
        try:
            corners = cv2.goodFeaturesToTrack(
                face_image,
                maxCorners=self.config.SHI_TOMASI['max_corners'],
                qualityLevel=self.config.SHI_TOMASI['quality_level'],
                minDistance=self.config.SHI_TOMASI['min_distance'],
                blockSize=self.config.SHI_TOMASI['block_size']
            )
            
            # Initialize feature vector
            feature_vector = np.zeros(100, dtype=np.float32)
            
            if corners is not None and len(corners) > 0:
                # Flatten corner coordinates and normalize
                corners_flat = corners.reshape(-1, 2)
                
                # Normalize coordinates to [0, 1]
                corners_flat[:, 0] /= face_image.shape[1]  # x coordinates
                corners_flat[:, 1] /= face_image.shape[0]  # y coordinates
                
                # Fill feature vector (pad with zeros if less than 50 corners)
                num_corners = min(50, len(corners_flat))
                feature_vector[:num_corners*2] = corners_flat[:num_corners].flatten()
            
            return feature_vector
            
        except Exception as e:
            logger.error(f"Error in Shi-Tomasi extraction: {e}")
            return np.zeros(100, dtype=np.float32)
    
    def _extract_canny_histogram(self, face_image):
        """
        Extract Canny edge histogram features
        
        Args:
            face_image: Grayscale face image
            
        Returns:
            numpy array of 32 histogram bins
        """
        try:
            # Apply Canny edge detection
            edges = cv2.Canny(
                face_image,
                threshold1=self.config.CANNY_EDGE['threshold1'],
                threshold2=self.config.CANNY_EDGE['threshold2'],
                apertureSize=self.config.CANNY_EDGE['aperture_size']
            )
            
            # Compute histogram of edge orientations
            # Use Sobel to get gradient directions
            sobelx = cv2.Sobel(edges, cv2.CV_64F, 1, 0, ksize=3)
            sobely = cv2.Sobel(edges, cv2.CV_64F, 0, 1, ksize=3)
            
            # Calculate gradient magnitude and direction
            magnitude = np.sqrt(sobelx**2 + sobely**2)
            direction = np.arctan2(sobely, sobelx)
            
            # Create histogram of edge directions
            hist, _ = np.histogram(
                direction[magnitude > 0],
                bins=self.config.CANNY_EDGE['histogram_bins'],
                range=(-np.pi, np.pi)
            )
            
            # Normalize histogram
            if np.sum(hist) > 0:
                hist = hist.astype(np.float32) / np.sum(hist)
            else:
                hist = hist.astype(np.float32)
            
            return hist
            
        except Exception as e:
            logger.error(f"Error in Canny histogram extraction: {e}")
            return np.zeros(32, dtype=np.float32)
    
    def _extract_gabor_features(self, face_image):
        """
        Extract Gabor filter features
        
        Args:
            face_image: Grayscale face image
            
        Returns:
            numpy array of 8 Gabor features (mean and std for 4 orientations)
        """
        try:
            features = []
            
            # Apply Gabor filters at different orientations
            for theta_deg in self.config.GABOR_FILTERS['orientations']:
                theta = np.deg2rad(theta_deg)
                
                # Create Gabor kernel
                kernel = cv2.getGaborKernel(
                    ksize=(self.config.GABOR_FILTERS['ksize'], 
                          self.config.GABOR_FILTERS['ksize']),
                    sigma=self.config.GABOR_FILTERS['sigma'],
                    theta=theta,
                    lambd=self.config.GABOR_FILTERS['lambda'],
                    gamma=self.config.GABOR_FILTERS['gamma'],
                    psi=self.config.GABOR_FILTERS['psi']
                )
                
                # Apply filter
                filtered = cv2.filter2D(face_image, cv2.CV_32F, kernel)
                
                # Extract mean and std as features
                features.append(np.mean(filtered))
                features.append(np.std(filtered))
            
            return np.array(features, dtype=np.float32)
            
        except Exception as e:
            logger.error(f"Error in Gabor feature extraction: {e}")
            return np.zeros(8, dtype=np.float32)
    
    def _extract_lbp_features(self, face_image):
        """
        Extract Local Binary Pattern (LBP) features
        
        Args:
            face_image: Grayscale face image
            
        Returns:
            numpy array of 16 LBP histogram features (4x4 grid)
        """
        try:
            # Compute LBP
            lbp = local_binary_pattern(
                face_image,
                P=self.config.LBP_SETTINGS['n_points'],
                R=self.config.LBP_SETTINGS['radius'],
                method=self.config.LBP_SETTINGS['method']
            )
            
            # Divide image into grid and compute histogram for each cell
            grid_x = self.config.LBP_SETTINGS['grid_x']
            grid_y = self.config.LBP_SETTINGS['grid_y']
            
            h, w = lbp.shape
            cell_h = h // grid_y
            cell_w = w // grid_x
            
            features = []
            
            for i in range(grid_y):
                for j in range(grid_x):
                    # Extract cell
                    cell = lbp[i*cell_h:(i+1)*cell_h, j*cell_w:(j+1)*cell_w]
                    
                    # Compute mean LBP value for this cell
                    features.append(np.mean(cell))
            
            # Normalize features
            features = np.array(features, dtype=np.float32)
            if np.std(features) > 0:
                features = (features - np.mean(features)) / (np.std(features) + 1e-8)
            
            return features
            
        except Exception as e:
            logger.error(f"Error in LBP feature extraction: {e}")
            return np.zeros(16, dtype=np.float32)
    
    def _extract_texture_features(self, face_image):
        """
        Extract texture analysis features
        
        Args:
            face_image: Grayscale face image
            
        Returns:
            numpy array of 8 texture features
        """
        try:
            # Divide face into regions
            grid_size = self.config.TEXTURE_ANALYSIS['grid_size']
            h, w = face_image.shape
            cell_h = h // grid_size
            cell_w = w // grid_size
            
            features = []
            
            # Sample from key facial regions (eyes, nose, mouth areas)
            regions = [
                (2, 2),  # Left eye region
                (2, 5),  # Right eye region
                (4, 3),  # Nose region
                (4, 4),  # Nose region
                (6, 2),  # Left mouth region
                (6, 5),  # Right mouth region
                (5, 3),  # Upper mouth
                (5, 4)   # Upper mouth
            ]
            
            for row, col in regions:
                if row < grid_size and col < grid_size:
                    # Extract region
                    cell = face_image[row*cell_h:(row+1)*cell_h, 
                                     col*cell_w:(col+1)*cell_w]
                    
                    # Compute texture feature (standard deviation)
                    features.append(np.std(cell))
                else:
                    features.append(0.0)
            
            # Normalize
            features = np.array(features, dtype=np.float32)
            if np.std(features) > 0:
                features = (features - np.mean(features)) / (np.std(features) + 1e-8)
            
            return features
            
        except Exception as e:
            logger.error(f"Error in texture feature extraction: {e}")
            return np.zeros(8, dtype=np.float32)
    
    def average_features(self, feature_list):
        """
        Average multiple feature vectors for robustness
        
        Args:
            feature_list: List of feature vectors
            
        Returns:
            Averaged feature vector
        """
        if not feature_list:
            return None
        
        # Stack and average
        feature_array = np.vstack(feature_list)
        averaged = np.mean(feature_array, axis=0)
        
        return averaged.astype(np.float32)
    
    def compare_features(self, features1, features2):
        """
        Compare two feature vectors using multiple metrics
        
        Args:
            features1: First feature vector
            features2: Second feature vector
            
        Returns:
            dict with similarity scores
        """
        try:
            # Ensure both are numpy arrays
            f1 = np.array(features1, dtype=np.float32)
            f2 = np.array(features2, dtype=np.float32)
            
            # Euclidean distance (normalized)
            euclidean_dist = np.linalg.norm(f1 - f2)
            euclidean_similarity = 1 / (1 + euclidean_dist)
            
            # Cosine similarity
            dot_product = np.dot(f1, f2)
            norm_product = np.linalg.norm(f1) * np.linalg.norm(f2)
            cosine_sim = dot_product / (norm_product + 1e-8)
            
            # Combined confidence score
            euclidean_weight = Config.AUTHENTICATION['euclidean_weight']
            cosine_weight = Config.AUTHENTICATION['cosine_weight']
            
            combined_score = (
                euclidean_similarity * euclidean_weight +
                cosine_sim * cosine_weight
            ) * 100  # Convert to percentage
            
            return {
                'euclidean_distance': float(euclidean_dist),
                'euclidean_similarity': float(euclidean_similarity),
                'cosine_similarity': float(cosine_sim),
                'combined_confidence': float(combined_score)
            }
            
        except Exception as e:
            logger.error(f"Error comparing features: {e}")
            return {
                'euclidean_distance': 999.0,
                'euclidean_similarity': 0.0,
                'cosine_similarity': 0.0,
                'combined_confidence': 0.0
            }


# Singleton instance
feature_extractor = FeatureExtractor()


def extract_features(face_image):
    """Convenience function to extract features"""
    return feature_extractor.extract_all_features(face_image)


def average_features(feature_list):
    """Convenience function to average features"""
    return feature_extractor.average_features(feature_list)


def compare_features(features1, features2):
    """Convenience function to compare features"""
    return feature_extractor.compare_features(features1, features2)