"""
Authentication Routes
Handles user registration, login, logout, and face verification
"""

from flask import Blueprint, request, jsonify, session, render_template
import cv2
import numpy as np
import base64
from datetime import datetime
import logging
from database import (
    insert_user,
    get_user_by_username,
    update_last_login,
    log_login_attempt,
    get_failed_login_count,
    lock_user_account,
    check_account_locked
)
from utils import (
    enroll_face,
    verify_face,
    reset_liveness_detector
)
from database.config import Config

logger = logging.getLogger(__name__)

# Create Blueprint
auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['GET'])
def register_page():
    """Render registration page"""
    return render_template('register.html')


@auth_bp.route('/login', methods=['GET'])
def login_page():
    """Render login page"""
    return render_template('login.html')


@auth_bp.route('/api/register/check-username', methods=['POST'])
def check_username():
    """Check if username is available"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        
        if not username:
            return jsonify({
                'success': False,
                'message': 'Username is required'
            }), 400
        
        # Validate username format
        if len(username) < 3:
            return jsonify({
                'success': False,
                'message': 'Username must be at least 3 characters'
            }), 400
        
        if len(username) > 50:
            return jsonify({
                'success': False,
                'message': 'Username must be less than 50 characters'
            }), 400
        
        if not username.isalnum():
            return jsonify({
                'success': False,
                'message': 'Username must contain only letters and numbers'
            }), 400
        
        # Check if username exists
        user = get_user_by_username(username)
        
        if user:
            return jsonify({
                'success': False,
                'available': False,
                'message': 'Username already taken'
            })
        
        return jsonify({
            'success': True,
            'available': True,
            'message': 'Username available'
        })
        
    except Exception as e:
        logger.error(f"Error checking username: {e}")
        return jsonify({
            'success': False,
            'message': 'Server error'
        }), 500


@auth_bp.route('/api/register/enroll', methods=['POST'])
def enroll():
    """Enroll user face from captured frames"""
    try:
        data = request.get_json()
        
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        frames_base64 = data.get('frames', [])
        
        # Validate inputs
        if not username or not email:
            return jsonify({
                'success': False,
                'message': 'Username and email are required'
            }), 400
        
        if len(frames_base64) < 5:
            return jsonify({
                'success': False,
                'message': 'Insufficient frames captured'
            }), 400
        
        # Check if username already exists
        existing_user = get_user_by_username(username)
        if existing_user:
            return jsonify({
                'success': False,
                'message': 'Username already exists'
            }), 400
        
        # Decode frames
        frames = []
        for frame_b64 in frames_base64:
            try:
                # Remove data URL prefix if present
                if ',' in frame_b64:
                    frame_b64 = frame_b64.split(',')[1]
                
                # Decode base64 to image
                img_data = base64.b64decode(frame_b64)
                nparr = np.frombuffer(img_data, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if frame is not None:
                    frames.append(frame)
            except Exception as decode_error:
                logger.warning(f"Failed to decode frame: {decode_error}")
                continue
        
        if len(frames) < 3:
            return jsonify({
                'success': False,
                'message': 'Failed to decode enough frames. Please try again.'
            }), 400
        
        # Enroll face
        enrollment_result = enroll_face(frames)
        
        if not enrollment_result['success']:
            return jsonify({
                'success': False,
                'message': enrollment_result['message']
            }), 400
        
        # Store user in database
        success = insert_user(
            username=username,
            email=email,
            face_template=enrollment_result['template'],
            template_hash=enrollment_result['template_hash'],
            quality_score=enrollment_result['quality_score']
        )
        
        if not success:
            return jsonify({
                'success': False,
                'message': 'Failed to create user account'
            }), 500
        
        logger.info(f"✓ User registered: {username}")
        
        return jsonify({
            'success': True,
            'message': f'Registration successful! Quality: {enrollment_result["quality_score"]}',
            'quality_score': enrollment_result['quality_score'],
            'num_valid_frames': enrollment_result['num_valid_frames']
        })
        
    except Exception as e:
        logger.error(f"Error in enrollment: {e}")
        return jsonify({
            'success': False,
            'message': f'Enrollment error: {str(e)}'
        }), 500


@auth_bp.route('/api/login/verify', methods=['POST'])
def login_verify():
    """Verify user login with face recognition"""
    try:
        data = request.get_json()
        
        username = data.get('username', '').strip()
        frame_base64 = data.get('frame', '')
        
        # Validate inputs
        if not username:
            return jsonify({
                'success': False,
                'message': 'Username is required'
            }), 400
        
        if not frame_base64:
            return jsonify({
                'success': False,
                'message': 'Face image is required'
            }), 400
        
        # Get user
        user = get_user_by_username(username)
        
        if not user:
            # Log failed attempt
            log_login_attempt(None, False, request.remote_addr, 0)
            
            return jsonify({
                'success': False,
                'message': 'Invalid username'
            }), 401
        
        user_id = user['id']
        
        # Check if account is locked
        if check_account_locked(user_id):
            return jsonify({
                'success': False,
                'message': 'Account is locked due to multiple failed login attempts. Please try again later.'
            }), 403
        
        # Decode frame
        try:
            if ',' in frame_base64:
                frame_base64 = frame_base64.split(',')[1]
            
            img_data = base64.b64decode(frame_base64)
            nparr = np.frombuffer(img_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if frame is None:
                raise ValueError("Failed to decode image")
                
        except Exception as decode_error:
            logger.error(f"Frame decode error: {decode_error}")
            return jsonify({
                'success': False,
                'message': 'Invalid image data'
            }), 400
        
        # Verify face
        verification_result = verify_face(
            frame=frame,
            stored_template=user['face_template'],
            quality_level=user['quality_score'],
            check_liveness=True
        )
        
        # Log login attempt
        log_login_attempt(
            user_id=user_id,
            success=verification_result['authenticated'],
            ip_address=request.remote_addr,
            confidence_score=verification_result.get('confidence', 0)
        )
        
        # Check authentication result
        if not verification_result['authenticated']:
            # Check failed login count
            failed_count = get_failed_login_count(user_id, minutes=30)
            
            # Lock account if too many failures
            if failed_count >= Config.SECURITY['max_login_attempts']:
                lock_user_account(user_id, Config.SECURITY['lockout_duration'])
                
                return jsonify({
                    'success': False,
                    'message': 'Too many failed attempts. Account locked for 30 minutes.',
                    'attempts_remaining': 0
                }), 403
            
            attempts_remaining = Config.SECURITY['max_login_attempts'] - failed_count
            
            return jsonify({
                'success': False,
                'message': verification_result['message'],
                'confidence': verification_result.get('confidence', 0),
                'attempts_remaining': attempts_remaining
            }), 401
        
        # Authentication successful - create session
        session.clear()
        session['user_id'] = user_id
        session['username'] = user['username']
        session['login_time'] = datetime.now().isoformat()
        session.permanent = True
        
        # Update last login
        update_last_login(user_id)
        
        # Reset liveness detector
        reset_liveness_detector()
        
        logger.info(f"✓ User logged in: {username}")
        
        return jsonify({
            'success': True,
            'message': 'Login successful!',
            'confidence': verification_result['confidence'],
            'redirect': '/dashboard'
        })
        
    except Exception as e:
        logger.error(f"Error in login verification: {e}")
        return jsonify({
            'success': False,
            'message': f'Login error: {str(e)}'
        }), 500


@auth_bp.route('/api/logout', methods=['POST'])
def logout():
    """Logout user"""
    try:
        username = session.get('username', 'Unknown')
        session.clear()
        reset_liveness_detector()
        
        logger.info(f"✓ User logged out: {username}")
        
        return jsonify({
            'success': True,
            'message': 'Logged out successfully',
            'redirect': '/'
        })
        
    except Exception as e:
        logger.error(f"Error in logout: {e}")
        return jsonify({
            'success': False,
            'message': 'Logout error'
        }), 500


@auth_bp.route('/api/session/check', methods=['GET'])
def check_session():
    """Check if user has active session"""
    try:
        if 'user_id' in session:
            return jsonify({
                'authenticated': True,
                'username': session.get('username'),
                'user_id': session.get('user_id')
            })
        else:
            return jsonify({
                'authenticated': False
            })
            
    except Exception as e:
        logger.error(f"Error checking session: {e}")
        return jsonify({
            'authenticated': False
        }), 500


@auth_bp.route('/api/liveness/reset', methods=['POST'])
def reset_liveness():
    """Reset liveness detector state"""
    try:
        reset_liveness_detector()
        return jsonify({
            'success': True,
            'message': 'Liveness detector reset'
        })
    except Exception as e:
        logger.error(f"Error resetting liveness detector: {e}")
        return jsonify({
            'success': False,
            'message': 'Reset failed'
        }), 500