"""
MySQL Database Connector
Handles all database connections and connection pooling
"""

import mysql.connector
from mysql.connector import pooling, Error
from contextlib import contextmanager
import logging
import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from database.config import Config
except ImportError:
    from config import Config

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DatabaseConnector:
    """MySQL Database Connection Manager with Connection Pooling"""
    
    _connection_pool = None
    
    @classmethod
    def initialize_pool(cls):
        """Initialize the connection pool"""
        try:
            if cls._connection_pool is None:
                cls._connection_pool = pooling.MySQLConnectionPool(
                    pool_name=Config.DB_CONFIG['pool_name'],
                    pool_size=Config.DB_CONFIG['pool_size'],
                    pool_reset_session=Config.DB_CONFIG['pool_reset_session'],
                    host=Config.DB_CONFIG['host'],
                    port=Config.DB_CONFIG['port'],
                    user=Config.DB_CONFIG['user'],
                    password=Config.DB_CONFIG['password'],
                    database=Config.DB_CONFIG['database'],
                    charset=Config.DB_CONFIG['charset'],
                    autocommit=Config.DB_CONFIG['autocommit']
                )
                logger.info(f"✓ Database connection pool initialized: {Config.DB_CONFIG['database']}")
                return True
        except Error as e:
            logger.error(f"✗ Error initializing connection pool: {e}")
            return False
    
    @classmethod
    def get_connection(cls):
        """Get a connection from the pool"""
        try:
            if cls._connection_pool is None:
                cls.initialize_pool()
            
            connection = cls._connection_pool.get_connection()
            return connection
        except Error as e:
            logger.error(f"✗ Error getting connection from pool: {e}")
            return None
    
    @classmethod
    @contextmanager
    def get_cursor(cls, dictionary=True, buffered=True):
        """
        Context manager for database cursor
        Usage:
            with DatabaseConnector.get_cursor() as cursor:
                cursor.execute("SELECT * FROM users")
                results = cursor.fetchall()
        """
        connection = cls.get_connection()
        cursor = None
        
        try:
            if connection:
                cursor = connection.cursor(dictionary=dictionary, buffered=buffered)
                yield cursor
                connection.commit()
        except Error as e:
            if connection:
                connection.rollback()
            logger.error(f"✗ Database error: {e}")
            raise
        finally:
            if cursor:
                cursor.close()
            if connection:
                connection.close()
    
    @classmethod
    def execute_query(cls, query, params=None, fetch=False, fetch_one=False):
        """
        Execute a SQL query
        
        Args:
            query (str): SQL query to execute
            params (tuple/dict): Query parameters
            fetch (bool): Whether to fetch results
            fetch_one (bool): Fetch only one result
            
        Returns:
            Results if fetch=True, else affected row count
        """
        try:
            with cls.get_cursor() as cursor:
                cursor.execute(query, params or ())
                
                if fetch_one:
                    return cursor.fetchone()
                elif fetch:
                    return cursor.fetchall()
                else:
                    return cursor.rowcount
        except Error as e:
            logger.error(f"✗ Query execution error: {e}")
            logger.error(f"Query: {query}")
            return None if fetch or fetch_one else 0
    
    @classmethod
    def execute_many(cls, query, data_list):
        """
        Execute multiple insert/update queries
        
        Args:
            query (str): SQL query with placeholders
            data_list (list): List of tuples with data
            
        Returns:
            Number of affected rows
        """
        try:
            with cls.get_cursor() as cursor:
                cursor.executemany(query, data_list)
                return cursor.rowcount
        except Error as e:
            logger.error(f"✗ Batch execution error: {e}")
            return 0
    
    @classmethod
    def test_connection(cls):
        """Test database connection"""
        try:
            with cls.get_cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
                if result:
                    logger.info("✓ Database connection test successful")
                    return True
        except Error as e:
            logger.error(f"✗ Database connection test failed: {e}")
            return False
    
    @classmethod
    def get_database_stats(cls):
        """Get database statistics"""
        stats = {
            'connected': False,
            'total_users': 0,
            'total_files': 0,
            'total_login_attempts': 0,
            'total_file_accesses': 0,
            'database_size': '0 MB'
        }
        
        try:
            # Check connection
            with cls.get_cursor() as cursor:
                stats['connected'] = True
                
                # Count users
                cursor.execute("SELECT COUNT(*) as count FROM users")
                result = cursor.fetchone()
                stats['total_users'] = result['count'] if result else 0
                
                # Count files
                cursor.execute("SELECT COUNT(*) as count FROM files")
                result = cursor.fetchone()
                stats['total_files'] = result['count'] if result else 0
                
                # Count login attempts
                cursor.execute("SELECT COUNT(*) as count FROM login_attempts")
                result = cursor.fetchone()
                stats['total_login_attempts'] = result['count'] if result else 0
                
                # Count file accesses
                cursor.execute("SELECT COUNT(*) as count FROM file_access_logs")
                result = cursor.fetchone()
                stats['total_file_accesses'] = result['count'] if result else 0
                
                # Get database size
                cursor.execute("""
                    SELECT 
                        ROUND(SUM(data_length + index_length) / 1024 / 1024, 2) as size_mb
                    FROM information_schema.tables
                    WHERE table_schema = %s
                """, (Config.DB_CONFIG['database'],))
                result = cursor.fetchone()
                if result and result['size_mb']:
                    stats['database_size'] = f"{result['size_mb']} MB"
                
        except Error as e:
            logger.error(f"✗ Error getting database stats: {e}")
        
        return stats
    
    @classmethod
    def close_pool(cls):
        """Close all connections in the pool (for cleanup)"""
        try:
            if cls._connection_pool:
                # Note: mysql-connector-python doesn't have a direct close_all method
                # Pool connections are closed when the program exits
                cls._connection_pool = None
                logger.info("✓ Database connection pool closed")
        except Exception as e:
            logger.error(f"✗ Error closing connection pool: {e}")


# Convenience functions for common operations

def insert_user(username, email, face_template, template_hash, quality_score):
    """Insert a new user"""
    query = """
        INSERT INTO users (username, email, face_template, template_hash, quality_score, created_at)
        VALUES (%s, %s, %s, %s, %s, NOW())
    """
    rows = DatabaseConnector.execute_query(
        query,
        (username, email, face_template, template_hash, quality_score)
    )
    return rows > 0


def get_user_by_username(username):
    """Get user by username"""
    query = "SELECT * FROM users WHERE username = %s AND is_active = 1"
    return DatabaseConnector.execute_query(query, (username,), fetch_one=True)


def get_user_by_id(user_id):
    """Get user by ID"""
    query = "SELECT * FROM users WHERE id = %s AND is_active = 1"
    return DatabaseConnector.execute_query(query, (user_id,), fetch_one=True)


def update_last_login(user_id):
    """Update user's last login time"""
    query = "UPDATE users SET last_login = NOW() WHERE id = %s"
    return DatabaseConnector.execute_query(query, (user_id,))


def log_login_attempt(user_id, success, ip_address, confidence_score=None):
    """Log a login attempt"""
    query = """
        INSERT INTO login_attempts 
        (user_id, success, ip_address, confidence_score, attempt_time)
        VALUES (%s, %s, %s, %s, NOW())
    """
    return DatabaseConnector.execute_query(
        query,
        (user_id, success, ip_address, confidence_score)
    )


def get_failed_login_count(user_id, minutes=30):
    """Get failed login attempts in last N minutes"""
    query = """
        SELECT COUNT(*) as count
        FROM login_attempts
        WHERE user_id = %s 
        AND success = 0
        AND attempt_time > DATE_SUB(NOW(), INTERVAL %s MINUTE)
    """
    result = DatabaseConnector.execute_query(query, (user_id, minutes), fetch_one=True)
    return result['count'] if result else 0


def lock_user_account(user_id, duration_seconds=1800):
    """Lock user account"""
    query = """
        UPDATE users 
        SET is_locked = 1, 
            locked_until = DATE_ADD(NOW(), INTERVAL %s SECOND)
        WHERE id = %s
    """
    return DatabaseConnector.execute_query(query, (duration_seconds, user_id))


def unlock_user_account(user_id):
    """Unlock user account"""
    query = """
        UPDATE users 
        SET is_locked = 0, 
            locked_until = NULL
        WHERE id = %s
    """
    return DatabaseConnector.execute_query(query, (user_id,))


def check_account_locked(user_id):
    """Check if account is locked"""
    query = """
        SELECT is_locked, locked_until
        FROM users
        WHERE id = %s
    """
    result = DatabaseConnector.execute_query(query, (user_id,), fetch_one=True)
    
    if not result:
        return False
    
    if result['is_locked']:
        # Check if lock has expired
        if result['locked_until']:
            query = "SELECT NOW() < %s as still_locked"
            lock_check = DatabaseConnector.execute_query(
                query,
                (result['locked_until'],),
                fetch_one=True
            )
            if lock_check and not lock_check['still_locked']:
                unlock_user_account(user_id)
                return False
            return True
        return True
    return False


def insert_file(user_id, filename, original_filename, file_size, file_type, encryption_key, salt):
    """Insert file record"""
    try:
        with DatabaseConnector.get_cursor() as cursor:
            query = """
                INSERT INTO files 
                (user_id, filename, original_filename, file_size, file_type, 
                 encryption_key, salt, is_locked, uploaded_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 1, NOW())
            """
            cursor.execute(
                query,
                (user_id, filename, original_filename, file_size, file_type, encryption_key, salt)
            )
            
            # Get the last inserted ID
            file_id = cursor.lastrowid
            
            if file_id:
                logger.info(f"✓ File record inserted with ID: {file_id}")
                return file_id
            else:
                logger.error("Failed to get last inserted ID")
                return None
    except Error as e:
        logger.error(f"✗ Error inserting file record: {e}")
        return None


def get_user_files(user_id):
    """Get all files for a user"""
    query = """
        SELECT id, original_filename, file_size, file_type, 
               is_locked, uploaded_at, last_accessed
        FROM files
        WHERE user_id = %s
        ORDER BY uploaded_at DESC
    """
    return DatabaseConnector.execute_query(query, (user_id,), fetch=True)


def get_file_by_id(file_id, user_id):
    """Get file by ID (with user verification)"""
    query = """
        SELECT * FROM files
        WHERE id = %s AND user_id = %s
    """
    return DatabaseConnector.execute_query(query, (file_id, user_id), fetch_one=True)


def unlock_file(file_id):
    """Unlock a file"""
    query = """
        UPDATE files
        SET is_locked = 0, last_accessed = NOW()
        WHERE id = %s
    """
    return DatabaseConnector.execute_query(query, (file_id,))


def lock_file(file_id):
    """Lock a file"""
    query = """
        UPDATE files
        SET is_locked = 1
        WHERE id = %s
    """
    return DatabaseConnector.execute_query(query, (file_id,))


def log_file_access(file_id, user_id, action, ip_address):
    """Log file access"""
    query = """
        INSERT INTO file_access_logs
        (file_id, user_id, action, ip_address, access_time)
        VALUES (%s, %s, %s, %s, NOW())
    """
    return DatabaseConnector.execute_query(query, (file_id, user_id, action, ip_address))


def delete_file(file_id, user_id):
    """Delete file record"""
    query = """
        DELETE FROM files
        WHERE id = %s AND user_id = %s
    """
    return DatabaseConnector.execute_query(query, (file_id, user_id))


def get_all_users(limit=100):
    """Get all users (for admin)"""
    query = """
        SELECT id, username, email, quality_score, is_active, is_locked,
               created_at, last_login
        FROM users
        ORDER BY created_at DESC
        LIMIT %s
    """
    return DatabaseConnector.execute_query(query, (limit,), fetch=True)


# Initialize connection pool on module import
DatabaseConnector.initialize_pool()