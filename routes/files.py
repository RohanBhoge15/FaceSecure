"""
File Management Routes
Handles file upload, encryption, decryption, access control
"""

from flask import Blueprint, request, jsonify, session, send_file
import os
import cv2
import numpy as np
import base64
from datetime import datetime
from werkzeug.utils import secure_filename
import io
import logging
from database import (
    get_user_by_id,
    insert_file,
    get_user_files,
    get_file_by_id,
    unlock_file,
    lock_file,
    log_file_access,
    delete_file
)
from utils import (
    encrypt_file,
    decrypt_file,
    is_allowed_file,
    generate_secure_filename,
    verify_face,
    reset_liveness_detector
)
from database.config import Config

logger = logging.getLogger(__name__)

# Create Blueprint
files_bp = Blueprint('files', __name__)


def login_required(f):
    """Decorator to require login"""
    from functools import wraps
    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({
                'success': False,
                'message': 'Authentication required',
                'redirect': '/login'
            }), 401
        return f(*args, **kwargs)
    return decorated_function


@files_bp.route('/api/files/list', methods=['GET'])
@login_required
def list_files():
    """Get list of user's files"""
    try:
        user_id = session['user_id']
        
        files = get_user_files(user_id)
        
        # Format file data
        file_list = []
        for file in files:
            file_list.append({
                'id': file['id'],
                'original_filename': file['original_filename'],
                'file_size': file['file_size'],
                'file_size_mb': round(file['file_size'] / (1024 * 1024), 2),
                'file_type': file['file_type'],
                'is_locked': bool(file['is_locked']),
                'uploaded_at': file['uploaded_at'].isoformat() if file['uploaded_at'] else None,
                'last_accessed': file['last_accessed'].isoformat() if file['last_accessed'] else None
            })
        
        return jsonify({
            'success': True,
            'files': file_list,
            'total_files': len(file_list)
        })
        
    except Exception as e:
        logger.error(f"Error listing files: {e}")
        return jsonify({
            'success': False,
            'message': f'Error retrieving files: {str(e)}'
        }), 500


@files_bp.route('/api/files/upload', methods=['POST'])
@login_required
def upload_file():
    """Upload and encrypt a file"""
    try:
        user_id = session['user_id']
        
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'message': 'No file provided'
            }), 400
        
        file = request.files['file']
        
        # Check if file is selected
        if file.filename == '':
            return jsonify({
                'success': False,
                'message': 'No file selected'
            }), 400
        
        # Validate file type
        if not is_allowed_file(file.filename):
            return jsonify({
                'success': False,
                'message': f'File type not allowed. Allowed types: {", ".join(Config.ALLOWED_EXTENSIONS)}'
            }), 400
        
        # Get original filename
        original_filename = secure_filename(file.filename)
        
        # Generate secure filename
        secure_name = generate_secure_filename(original_filename)
        
        # Save file temporarily
        temp_path = os.path.join(Config.UPLOAD_FOLDER, f'temp_{secure_name}')
        os.makedirs(os.path.dirname(temp_path), exist_ok=True)
        file.save(temp_path)
        
        # Check file size
        file_size = os.path.getsize(temp_path)
        if file_size > Config.MAX_CONTENT_LENGTH:
            os.remove(temp_path)
            return jsonify({
                'success': False,
                'message': f'File too large. Maximum size: {Config.MAX_CONTENT_LENGTH / (1024*1024):.0f}MB'
            }), 400
        
        # Encrypt file
        encrypted_path = os.path.join(Config.UPLOAD_FOLDER, f'enc_{secure_name}')
        try:
            encryption_result = encrypt_file(temp_path, encrypted_path)
        except Exception as encrypt_error:
            logger.error(f"Encryption exception: {encrypt_error}")
            if os.path.exists(temp_path):
                os.remove(temp_path)
            return jsonify({
                'success': False,
                'message': f'Encryption error: {str(encrypt_error)}'
            }), 500
        
        # Remove temporary file
        if os.path.exists(temp_path):
            os.remove(temp_path)
        
        if not encryption_result['success']:
            if os.path.exists(encrypted_path):
                os.remove(encrypted_path)
            return jsonify({
                'success': False,
                'message': f'Encryption failed: {encryption_result["message"]}'
            }), 500
        
        # Get file type
        file_type = os.path.splitext(original_filename)[1][1:].lower()
        
        # Store file metadata in database
        file_id = insert_file(
            user_id=user_id,
            filename=f'enc_{secure_name}',
            original_filename=original_filename,
            file_size=file_size,
            file_type=file_type,
            encryption_key=encryption_result['key'],
            salt=encryption_result['salt']
        )
        
        if not file_id:
            # Clean up encrypted file if database insert fails
            if os.path.exists(encrypted_path):
                os.remove(encrypted_path)
            
            return jsonify({
                'success': False,
                'message': 'Failed to save file metadata'
            }), 500
        
        # Log file upload
        log_file_access(file_id, user_id, 'UPLOAD', request.remote_addr)
        
        logger.info(f"✓ File uploaded: {original_filename} by user {user_id}")
        
        return jsonify({
            'success': True,
            'message': 'File uploaded and encrypted successfully',
            'file_id': file_id,
            'filename': original_filename,
            'file_size': file_size,
            'file_size_mb': round(file_size / (1024 * 1024), 2)
        })
        
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        return jsonify({
            'success': False,
            'message': f'Upload error: {str(e)}'
        }), 500


@files_bp.route('/api/files/unlock', methods=['POST'])
@login_required
def unlock_file_endpoint():
    """Unlock file with face verification"""
    try:
        data = request.get_json()
        user_id = session['user_id']
        
        file_id = data.get('file_id')
        frame_base64 = data.get('frame', '')
        
        # Validate inputs
        if not file_id:
            return jsonify({
                'success': False,
                'message': 'File ID is required'
            }), 400
        
        if not frame_base64:
            return jsonify({
                'success': False,
                'message': 'Face verification image is required'
            }), 400
        
        # Get file
        file_data = get_file_by_id(file_id, user_id)
        
        if not file_data:
            return jsonify({
                'success': False,
                'message': 'File not found or access denied'
            }), 404
        
        # Get user data for face verification
        user = get_user_by_id(user_id)
        
        if not user:
            return jsonify({
                'success': False,
                'message': 'User not found'
            }), 404
        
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
        
        if not verification_result['authenticated']:
            return jsonify({
                'success': False,
                'message': f'Face verification failed: {verification_result["message"]}',
                'confidence': verification_result.get('confidence', 0)
            }), 401
        
        # Unlock file
        unlock_file(file_id)
        
        # Log access
        log_file_access(file_id, user_id, 'UNLOCK', request.remote_addr)
        
        logger.info(f"✓ File unlocked: {file_data['original_filename']} by user {user_id}")
        
        return jsonify({
            'success': True,
            'message': 'File unlocked successfully',
            'confidence': verification_result['confidence'],
            'file_id': file_id
        })
        
    except Exception as e:
        logger.error(f"Error unlocking file: {e}")
        return jsonify({
            'success': False,
            'message': f'Unlock error: {str(e)}'
        }), 500


@files_bp.route('/api/files/download/<int:file_id>', methods=['GET'])
@login_required
def download_file(file_id):
    """Download decrypted file"""
    try:
        user_id = session['user_id']
        
        # Get file
        file_data = get_file_by_id(file_id, user_id)
        
        if not file_data:
            return jsonify({
                'success': False,
                'message': 'File not found or access denied'
            }), 404
        
        # Check if file is unlocked
        if file_data['is_locked']:
            return jsonify({
                'success': False,
                'message': 'File is locked. Please unlock first.'
            }), 403
        
        # Get encrypted file path
        encrypted_path = os.path.join(Config.UPLOAD_FOLDER, file_data['filename'])
        
        if not os.path.exists(encrypted_path):
            return jsonify({
                'success': False,
                'message': 'Encrypted file not found on server'
            }), 404
        
        # Decrypt file
        decryption_result = decrypt_file(
            encrypted_path=encrypted_path,
            key=file_data['encryption_key'],
            output_path=None  # Return data in memory
        )
        
        if not decryption_result['success']:
            return jsonify({
                'success': False,
                'message': f'Decryption failed: {decryption_result["message"]}'
            }), 500
        
        # Log download
        log_file_access(file_id, user_id, 'DOWNLOAD', request.remote_addr)
        
        logger.info(f"✓ File downloaded: {file_data['original_filename']} by user {user_id}")
        
        # Send file
        return send_file(
            io.BytesIO(decryption_result['decrypted_data']),
            as_attachment=True,
            download_name=file_data['original_filename'],
            mimetype='application/octet-stream'
        )
        
    except Exception as e:
        logger.error(f"Error downloading file: {e}")
        return jsonify({
            'success': False,
            'message': f'Download error: {str(e)}'
        }), 500


@files_bp.route('/api/files/preview/<int:file_id>', methods=['GET'])
@login_required
def preview_file(file_id):
    """Preview file content (for images and text files)"""
    try:
        user_id = session['user_id']
        
        # Get file
        file_data = get_file_by_id(file_id, user_id)
        
        if not file_data:
            return jsonify({
                'success': False,
                'message': 'File not found or access denied'
            }), 404
        
        # Check if file is unlocked
        if file_data['is_locked']:
            return jsonify({
                'success': False,
                'message': 'File is locked. Please unlock first.'
            }), 403
        
        # Get encrypted file path
        encrypted_path = os.path.join(Config.UPLOAD_FOLDER, file_data['filename'])
        
        if not os.path.exists(encrypted_path):
            return jsonify({
                'success': False,
                'message': 'Encrypted file not found on server'
            }), 404
        
        # Decrypt file
        decryption_result = decrypt_file(
            encrypted_path=encrypted_path,
            key=file_data['encryption_key'],
            output_path=None
        )
        
        if not decryption_result['success']:
            return jsonify({
                'success': False,
                'message': f'Decryption failed: {decryption_result["message"]}'
            }), 500
        
        decrypted_data = decryption_result['decrypted_data']
        file_type = file_data['file_type'].lower()
        
        # Log preview
        log_file_access(file_id, user_id, 'PREVIEW', request.remote_addr)
        
        # Handle different file types
        if file_type in ['png', 'jpg', 'jpeg', 'gif']:
            # Image preview - return base64 encoded
            base64_data = base64.b64encode(decrypted_data).decode('utf-8')
            mime_type = f'image/{file_type if file_type != "jpg" else "jpeg"}'
            
            return jsonify({
                'success': True,
                'preview_type': 'image',
                'data': f'data:{mime_type};base64,{base64_data}',
                'filename': file_data['original_filename']
            })
            
        elif file_type == 'txt':
            # Text preview
            try:
                text_content = decrypted_data.decode('utf-8')
                return jsonify({
                    'success': True,
                    'preview_type': 'text',
                    'data': text_content,
                    'filename': file_data['original_filename']
                })
            except UnicodeDecodeError:
                return jsonify({
                    'success': False,
                    'message': 'Unable to decode text file'
                }), 400
        
        else:
            # Unsupported preview type
            return jsonify({
                'success': False,
                'message': f'Preview not supported for {file_type} files. Please download instead.'
            }), 400
        
    except Exception as e:
        logger.error(f"Error previewing file: {e}")
        return jsonify({
            'success': False,
            'message': f'Preview error: {str(e)}'
        }), 500


@files_bp.route('/api/files/lock/<int:file_id>', methods=['POST'])
@login_required
def lock_file_endpoint(file_id):
    """Lock a file"""
    try:
        user_id = session['user_id']
        
        # Get file
        file_data = get_file_by_id(file_id, user_id)
        
        if not file_data:
            return jsonify({
                'success': False,
                'message': 'File not found or access denied'
            }), 404
        
        # Lock file
        lock_file(file_id)
        
        # Log action
        log_file_access(file_id, user_id, 'LOCK', request.remote_addr)
        
        logger.info(f"✓ File locked: {file_data['original_filename']} by user {user_id}")
        
        return jsonify({
            'success': True,
            'message': 'File locked successfully'
        })
        
    except Exception as e:
        logger.error(f"Error locking file: {e}")
        return jsonify({
            'success': False,
            'message': f'Lock error: {str(e)}'
        }), 500


@files_bp.route('/api/files/delete/<int:file_id>', methods=['DELETE'])
@login_required
def delete_file_endpoint(file_id):
    """Delete a file"""
    try:
        user_id = session['user_id']
        
        # Get file
        file_data = get_file_by_id(file_id, user_id)
        
        if not file_data:
            return jsonify({
                'success': False,
                'message': 'File not found or access denied'
            }), 404
        
        # Get encrypted file path
        encrypted_path = os.path.join(Config.UPLOAD_FOLDER, file_data['filename'])
        
        # Log deletion
        log_file_access(file_id, user_id, 'DELETE', request.remote_addr)
        
        # Delete from database
        delete_file(file_id, user_id)
        
        # Securely delete physical file
        from utils import secure_delete_file
        if os.path.exists(encrypted_path):
            secure_delete_file(encrypted_path)
        
        logger.info(f"✓ File deleted: {file_data['original_filename']} by user {user_id}")
        
        return jsonify({
            'success': True,
            'message': 'File deleted successfully'
        })
        
    except Exception as e:
        logger.error(f"Error deleting file: {e}")
        return jsonify({
            'success': False,
            'message': f'Delete error: {str(e)}'
        }), 500