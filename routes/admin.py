"""
Admin Dashboard Routes
Provides system monitoring, analytics, and user management
"""

from flask import Blueprint, request, jsonify, session, render_template
from datetime import datetime, timedelta
import logging
from database import (
    get_all_users,
    get_user_by_id,
    unlock_user_account,
    DatabaseConnector
)
from routes.analytics import get_system_statistics, generate_all_charts
from database.config import Config

logger = logging.getLogger(__name__)

# Create Blueprint
admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """Decorator to require admin authentication"""
    from functools import wraps
    
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({
                'success': False,
                'message': 'Authentication required',
                'redirect': '/login'
            }), 401
        
        # Check if user is admin (username = 'admin')
        username = session.get('username', '')
        if username != Config.ADMIN['default_username']:
            return jsonify({
                'success': False,
                'message': 'Admin access required'
            }), 403
        
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/admin')
def admin_page():
    """Render admin dashboard page"""
    if 'user_id' not in session:
        return render_template('login.html')
    
    username = session.get('username', '')
    if username != Config.ADMIN['default_username']:
        return render_template('dashboard.html')
    
    return render_template('admin.html')


@admin_bp.route('/api/admin/statistics', methods=['GET'])
@admin_required
def get_statistics():
    """Get comprehensive system statistics"""
    try:
        stats = get_system_statistics()
        
        return jsonify({
            'success': True,
            'statistics': stats,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        return jsonify({
            'success': False,
            'message': f'Error retrieving statistics: {str(e)}'
        }), 500


@admin_bp.route('/api/admin/charts/generate', methods=['POST'])
@admin_required
def generate_charts():
    """Generate all analytics charts"""
    try:
        charts = generate_all_charts()
        
        # Filter out None values
        available_charts = {k: v for k, v in charts.items() if v is not None}
        
        return jsonify({
            'success': True,
            'charts': available_charts,
            'message': f'Generated {len(available_charts)} charts'
        })
        
    except Exception as e:
        logger.error(f"Error generating charts: {e}")
        return jsonify({
            'success': False,
            'message': f'Error generating charts: {str(e)}'
        }), 500


@admin_bp.route('/api/admin/users', methods=['GET'])
@admin_required
def get_users():
    """Get list of all users"""
    try:
        limit = request.args.get('limit', Config.ADMIN['max_users_display'], type=int)
        
        users = get_all_users(limit)
        
        # Format user data
        user_list = []
        for user in users:
            user_list.append({
                'id': user['id'],
                'username': user['username'],
                'email': user['email'],
                'quality_score': user['quality_score'],
                'is_active': bool(user['is_active']),
                'is_locked': bool(user['is_locked']),
                'created_at': user['created_at'].isoformat() if user['created_at'] else None,
                'last_login': user['last_login'].isoformat() if user['last_login'] else None
            })
        
        return jsonify({
            'success': True,
            'users': user_list,
            'total_users': len(user_list)
        })
        
    except Exception as e:
        logger.error(f"Error getting users: {e}")
        return jsonify({
            'success': False,
            'message': f'Error retrieving users: {str(e)}'
        }), 500


@admin_bp.route('/api/admin/users/<int:user_id>', methods=['GET'])
@admin_required
def get_user_details(user_id):
    """Get detailed information about a specific user"""
    try:
        user = get_user_by_id(user_id)
        
        if not user:
            return jsonify({
                'success': False,
                'message': 'User not found'
            }), 404
        
        # Get user's files
        with DatabaseConnector.get_cursor() as cursor:
            cursor.execute("""
                SELECT COUNT(*) as count, SUM(file_size) as total_size
                FROM files
                WHERE user_id = %s
            """, (user_id,))
            file_stats = cursor.fetchone()
            
            # Get login history
            cursor.execute("""
                SELECT 
                    attempt_time,
                    success,
                    confidence_score,
                    ip_address
                FROM login_attempts
                WHERE user_id = %s
                ORDER BY attempt_time DESC
                LIMIT 10
            """, (user_id,))
            login_history = cursor.fetchall()
            
            # Get file access history
            cursor.execute("""
                SELECT 
                    fal.access_time,
                    fal.action,
                    f.original_filename
                FROM file_access_logs fal
                JOIN files f ON fal.file_id = f.id
                WHERE fal.user_id = %s
                ORDER BY fal.access_time DESC
                LIMIT 10
            """, (user_id,))
            access_history = cursor.fetchall()
        
        # Format login history
        formatted_logins = []
        for login in login_history:
            formatted_logins.append({
                'attempt_time': login['attempt_time'].isoformat() if login['attempt_time'] else None,
                'success': bool(login['success']),
                'confidence_score': float(login['confidence_score']) if login['confidence_score'] else None,
                'ip_address': login['ip_address']
            })
        
        # Format access history
        formatted_accesses = []
        for access in access_history:
            formatted_accesses.append({
                'access_time': access['access_time'].isoformat() if access['access_time'] else None,
                'action': access['action'],
                'filename': access['original_filename']
            })
        
        return jsonify({
            'success': True,
            'user': {
                'id': user['id'],
                'username': user['username'],
                'email': user['email'],
                'quality_score': user['quality_score'],
                'is_active': bool(user['is_active']),
                'is_locked': bool(user['is_locked']),
                'created_at': user['created_at'].isoformat() if user['created_at'] else None,
                'last_login': user['last_login'].isoformat() if user['last_login'] else None,
                'file_count': file_stats['count'] if file_stats else 0,
                'total_storage': file_stats['total_size'] if file_stats and file_stats['total_size'] else 0,
                'login_history': formatted_logins,
                'access_history': formatted_accesses
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting user details: {e}")
        return jsonify({
            'success': False,
            'message': f'Error retrieving user details: {str(e)}'
        }), 500


@admin_bp.route('/api/admin/users/<int:user_id>/unlock', methods=['POST'])
@admin_required
def unlock_user(user_id):
    """Unlock a locked user account"""
    try:
        user = get_user_by_id(user_id)
        
        if not user:
            return jsonify({
                'success': False,
                'message': 'User not found'
            }), 404
        
        unlock_user_account(user_id)
        
        logger.info(f"✓ Admin unlocked user account: {user['username']}")
        
        return jsonify({
            'success': True,
            'message': f'User account unlocked: {user["username"]}'
        })
        
    except Exception as e:
        logger.error(f"Error unlocking user: {e}")
        return jsonify({
            'success': False,
            'message': f'Error unlocking user: {str(e)}'
        }), 500


@admin_bp.route('/api/admin/users/<int:user_id>/toggle-active', methods=['POST'])
@admin_required
def toggle_user_active(user_id):
    """Toggle user active status"""
    try:
        user = get_user_by_id(user_id)
        
        if not user:
            return jsonify({
                'success': False,
                'message': 'User not found'
            }), 404
        
        # Don't allow deactivating admin
        if user['username'] == Config.ADMIN['default_username']:
            return jsonify({
                'success': False,
                'message': 'Cannot deactivate admin account'
            }), 403
        
        new_status = not bool(user['is_active'])
        
        with DatabaseConnector.get_cursor() as cursor:
            cursor.execute("""
                UPDATE users
                SET is_active = %s
                WHERE id = %s
            """, (new_status, user_id))
        
        status_text = 'activated' if new_status else 'deactivated'
        logger.info(f"✓ Admin {status_text} user: {user['username']}")
        
        return jsonify({
            'success': True,
            'message': f'User {status_text}: {user["username"]}',
            'is_active': new_status
        })
        
    except Exception as e:
        logger.error(f"Error toggling user status: {e}")
        return jsonify({
            'success': False,
            'message': f'Error toggling user status: {str(e)}'
        }), 500


@admin_bp.route('/api/admin/logs/login', methods=['GET'])
@admin_required
def get_login_logs():
    """Get recent login attempts"""
    try:
        limit = request.args.get('limit', 50, type=int)
        success_filter = request.args.get('success', None)
        
        with DatabaseConnector.get_cursor() as cursor:
            query = """
                SELECT 
                    la.id,
                    la.user_id,
                    u.username,
                    la.success,
                    la.confidence_score,
                    la.ip_address,
                    la.failure_reason,
                    la.attempt_time
                FROM login_attempts la
                LEFT JOIN users u ON la.user_id = u.id
            """
            
            params = []
            
            if success_filter is not None:
                query += " WHERE la.success = %s"
                params.append(int(success_filter))
            
            query += " ORDER BY la.attempt_time DESC LIMIT %s"
            params.append(limit)
            
            cursor.execute(query, tuple(params))
            logs = cursor.fetchall()
        
        # Format logs
        formatted_logs = []
        for log in logs:
            formatted_logs.append({
                'id': log['id'],
                'user_id': log['user_id'],
                'username': log['username'] if log['username'] else 'Unknown',
                'success': bool(log['success']),
                'confidence_score': float(log['confidence_score']) if log['confidence_score'] else None,
                'ip_address': log['ip_address'],
                'failure_reason': log['failure_reason'],
                'attempt_time': log['attempt_time'].isoformat() if log['attempt_time'] else None
            })
        
        return jsonify({
            'success': True,
            'logs': formatted_logs,
            'total_logs': len(formatted_logs)
        })
        
    except Exception as e:
        logger.error(f"Error getting login logs: {e}")
        return jsonify({
            'success': False,
            'message': f'Error retrieving login logs: {str(e)}'
        }), 500


@admin_bp.route('/api/admin/logs/file-access', methods=['GET'])
@admin_required
def get_file_access_logs():
    """Get recent file access logs"""
    try:
        limit = request.args.get('limit', 50, type=int)
        action_filter = request.args.get('action', None)
        
        with DatabaseConnector.get_cursor() as cursor:
            query = """
                SELECT 
                    fal.id,
                    fal.file_id,
                    fal.user_id,
                    u.username,
                    f.original_filename,
                    fal.action,
                    fal.ip_address,
                    fal.access_time
                FROM file_access_logs fal
                LEFT JOIN users u ON fal.user_id = u.id
                LEFT JOIN files f ON fal.file_id = f.id
            """
            
            params = []
            
            if action_filter:
                query += " WHERE fal.action = %s"
                params.append(action_filter)
            
            query += " ORDER BY fal.access_time DESC LIMIT %s"
            params.append(limit)
            
            cursor.execute(query, tuple(params))
            logs = cursor.fetchall()
        
        # Format logs
        formatted_logs = []
        for log in logs:
            formatted_logs.append({
                'id': log['id'],
                'file_id': log['file_id'],
                'user_id': log['user_id'],
                'username': log['username'] if log['username'] else 'Unknown',
                'filename': log['original_filename'] if log['original_filename'] else 'Deleted',
                'action': log['action'],
                'ip_address': log['ip_address'],
                'access_time': log['access_time'].isoformat() if log['access_time'] else None
            })
        
        return jsonify({
            'success': True,
            'logs': formatted_logs,
            'total_logs': len(formatted_logs)
        })
        
    except Exception as e:
        logger.error(f"Error getting file access logs: {e}")
        return jsonify({
            'success': False,
            'message': f'Error retrieving file access logs: {str(e)}'
        }), 500


@admin_bp.route('/api/admin/logs/system', methods=['GET'])
@admin_required
def get_system_logs():
    """Get recent system logs"""
    try:
        limit = request.args.get('limit', 50, type=int)
        level_filter = request.args.get('level', None)
        
        with DatabaseConnector.get_cursor() as cursor:
            query = """
                SELECT 
                    id,
                    log_level,
                    module,
                    message,
                    user_id,
                    ip_address,
                    created_at
                FROM system_logs
            """
            
            params = []
            
            if level_filter:
                query += " WHERE log_level = %s"
                params.append(level_filter)
            
            query += " ORDER BY created_at DESC LIMIT %s"
            params.append(limit)
            
            cursor.execute(query, tuple(params))
            logs = cursor.fetchall()
        
        # Format logs
        formatted_logs = []
        for log in logs:
            formatted_logs.append({
                'id': log['id'],
                'log_level': log['log_level'],
                'module': log['module'],
                'message': log['message'],
                'user_id': log['user_id'],
                'ip_address': log['ip_address'],
                'created_at': log['created_at'].isoformat() if log['created_at'] else None
            })
        
        return jsonify({
            'success': True,
            'logs': formatted_logs,
            'total_logs': len(formatted_logs)
        })
        
    except Exception as e:
        logger.error(f"Error getting system logs: {e}")
        return jsonify({
            'success': False,
            'message': f'Error retrieving system logs: {str(e)}'
        }), 500


@admin_bp.route('/api/admin/database/health', methods=['GET'])
@admin_required
def get_database_health():
    """Get database health and statistics"""
    try:
        db_stats = DatabaseConnector.get_database_stats()
        
        return jsonify({
            'success': True,
            'database': db_stats
        })
        
    except Exception as e:
        logger.error(f"Error getting database health: {e}")
        return jsonify({
            'success': False,
            'message': f'Error retrieving database health: {str(e)}'
        }), 500


@admin_bp.route('/api/admin/analytics/summary', methods=['GET'])
@admin_required
def get_analytics_summary():
    """Get quick analytics summary"""
    try:
        with DatabaseConnector.get_cursor() as cursor:
            # Today's statistics
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_logins,
                    SUM(success) as successful_logins,
                    AVG(CASE WHEN success = 1 THEN confidence_score END) as avg_confidence
                FROM login_attempts
                WHERE DATE(attempt_time) = CURDATE()
            """)
            today_logins = cursor.fetchone()
            
            # This week's file uploads
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM files
                WHERE uploaded_at >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)
            """)
            week_uploads = cursor.fetchone()
            
            # Active users this week
            cursor.execute("""
                SELECT COUNT(DISTINCT user_id) as count
                FROM login_attempts
                WHERE attempt_time >= DATE_SUB(NOW(), INTERVAL 7 DAY)
                AND success = 1
            """)
            active_users = cursor.fetchone()
            
            # Failed attempts today
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM login_attempts
                WHERE DATE(attempt_time) = CURDATE()
                AND success = 0
            """)
            failed_today = cursor.fetchone()
        
        return jsonify({
            'success': True,
            'summary': {
                'today_logins': today_logins['total_logins'] if today_logins else 0,
                'today_successful': today_logins['successful_logins'] if today_logins and today_logins['successful_logins'] else 0,
                'today_avg_confidence': round(float(today_logins['avg_confidence']), 2) if today_logins and today_logins['avg_confidence'] else 0,
                'week_uploads': week_uploads['count'] if week_uploads else 0,
                'week_active_users': active_users['count'] if active_users else 0,
                'today_failed_attempts': failed_today['count'] if failed_today else 0
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting analytics summary: {e}")
        return jsonify({
            'success': False,
            'message': f'Error retrieving analytics summary: {str(e)}'
        }), 500