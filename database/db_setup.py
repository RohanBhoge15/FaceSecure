"""
Database Setup and Initialization
Creates all necessary tables and sets up the database schema
"""

import mysql.connector
from mysql.connector import Error
import sys
import logging
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from database.config import Config
except ImportError:
    from config import Config

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DatabaseSetup:
    """Database initialization and table creation"""
    
    @staticmethod
    def create_database():
        """Create the database if it doesn't exist"""
        try:
            connection = mysql.connector.connect(
                host=Config.DB_CONFIG['host'],
                port=Config.DB_CONFIG['port'],
                user=Config.DB_CONFIG['user'],
                password=Config.DB_CONFIG['password']
            )
            
            cursor = connection.cursor()
            
            # Create database
            db_name = Config.DB_CONFIG['database']
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            logger.info(f"✓ Database '{db_name}' created or already exists")
            
            cursor.close()
            connection.close()
            return True
            
        except Error as e:
            logger.error(f"✗ Error creating database: {e}")
            return False
    
    @staticmethod
    def get_connection():
        """Get database connection"""
        try:
            connection = mysql.connector.connect(
                host=Config.DB_CONFIG['host'],
                port=Config.DB_CONFIG['port'],
                user=Config.DB_CONFIG['user'],
                password=Config.DB_CONFIG['password'],
                database=Config.DB_CONFIG['database']
            )
            return connection
        except Error as e:
            logger.error(f"✗ Error connecting to database: {e}")
            return None
    
    @staticmethod
    def create_tables():
        """Create all necessary tables"""
        connection = DatabaseSetup.get_connection()
        if not connection:
            return False
        
        cursor = connection.cursor()
        
        try:
            # ==================== USERS TABLE ====================
            logger.info("Creating users table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    email VARCHAR(100) UNIQUE NOT NULL,
                    face_template MEDIUMBLOB NOT NULL,
                    template_hash VARCHAR(128) NOT NULL,
                    quality_score ENUM('HIGH', 'MEDIUM', 'LOW') DEFAULT 'MEDIUM',
                    is_active BOOLEAN DEFAULT TRUE,
                    is_locked BOOLEAN DEFAULT FALSE,
                    locked_until DATETIME NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_login DATETIME NULL,
                    INDEX idx_username (username),
                    INDEX idx_email (email),
                    INDEX idx_active (is_active),
                    INDEX idx_locked (is_locked)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            logger.info("✓ Users table created")
            
            # ==================== FILES TABLE ====================
            logger.info("Creating files table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    filename VARCHAR(255) NOT NULL,
                    original_filename VARCHAR(255) NOT NULL,
                    file_size INT NOT NULL,
                    file_type VARCHAR(50) NOT NULL,
                    encryption_key TEXT NOT NULL,
                    salt VARCHAR(64) NOT NULL,
                    is_locked BOOLEAN DEFAULT TRUE,
                    uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_accessed DATETIME NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id),
                    INDEX idx_filename (filename),
                    INDEX idx_locked (is_locked),
                    INDEX idx_uploaded (uploaded_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            logger.info("✓ Files table created")
            
            # ==================== LOGIN ATTEMPTS TABLE ====================
            logger.info("Creating login_attempts table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS login_attempts (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NULL,
                    username VARCHAR(50) NULL,
                    success BOOLEAN NOT NULL,
                    ip_address VARCHAR(45) NULL,
                    confidence_score DECIMAL(5,2) NULL,
                    failure_reason VARCHAR(255) NULL,
                    attempt_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
                    INDEX idx_user_id (user_id),
                    INDEX idx_success (success),
                    INDEX idx_attempt_time (attempt_time),
                    INDEX idx_ip_address (ip_address)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            logger.info("✓ Login attempts table created")
            
            # ==================== FILE ACCESS LOGS TABLE ====================
            logger.info("Creating file_access_logs table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS file_access_logs (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    file_id INT NOT NULL,
                    user_id INT NOT NULL,
                    action ENUM('UNLOCK', 'DOWNLOAD', 'PREVIEW', 'LOCK', 'DELETE') NOT NULL,
                    ip_address VARCHAR(45) NULL,
                    access_time DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (file_id) REFERENCES files(id) ON DELETE CASCADE,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_file_id (file_id),
                    INDEX idx_user_id (user_id),
                    INDEX idx_action (action),
                    INDEX idx_access_time (access_time)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            logger.info("✓ File access logs table created")
            
            # ==================== SYSTEM LOGS TABLE ====================
            logger.info("Creating system_logs table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS system_logs (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    log_level ENUM('INFO', 'WARNING', 'ERROR', 'CRITICAL') NOT NULL,
                    module VARCHAR(100) NOT NULL,
                    message TEXT NOT NULL,
                    user_id INT NULL,
                    ip_address VARCHAR(45) NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
                    INDEX idx_log_level (log_level),
                    INDEX idx_module (module),
                    INDEX idx_created_at (created_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            logger.info("✓ System logs table created")
            
            # ==================== ANALYTICS CACHE TABLE ====================
            logger.info("Creating analytics_cache table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS analytics_cache (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    metric_name VARCHAR(100) UNIQUE NOT NULL,
                    metric_value TEXT NOT NULL,
                    last_updated DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_metric_name (metric_name),
                    INDEX idx_last_updated (last_updated)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            logger.info("✓ Analytics cache table created")
            
            # ==================== SESSIONS TABLE (for file-based sessions metadata) ====================
            logger.info("Creating sessions table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    session_id VARCHAR(255) UNIQUE NOT NULL,
                    user_id INT NOT NULL,
                    ip_address VARCHAR(45) NULL,
                    user_agent TEXT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_activity DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    expires_at DATETIME NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_session_id (session_id),
                    INDEX idx_user_id (user_id),
                    INDEX idx_expires_at (expires_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            logger.info("✓ Sessions table created")
            
            connection.commit()
            logger.info("✓ All tables created successfully")
            return True
            
        except Error as e:
            logger.error(f"✗ Error creating tables: {e}")
            connection.rollback()
            return False
        finally:
            cursor.close()
            connection.close()
    
    @staticmethod
    def create_admin_user():
        """Create default admin user"""
        connection = DatabaseSetup.get_connection()
        if not connection:
            return False
        
        cursor = connection.cursor()
        
        try:
            # Check if admin already exists
            cursor.execute("SELECT id FROM users WHERE username = %s", (Config.ADMIN['default_username'],))
            if cursor.fetchone():
                logger.info("✓ Admin user already exists")
                return True
            
            # Create a dummy face template for admin (will be updated on first login)
            import numpy as np
            dummy_template = np.zeros(164, dtype=np.float32).tobytes()
            dummy_hash = "admin_placeholder_hash"
            
            cursor.execute("""
                INSERT INTO users (username, email, face_template, template_hash, quality_score, created_at)
                VALUES (%s, %s, %s, %s, %s, NOW())
            """, (
                Config.ADMIN['default_username'],
                Config.ADMIN['default_email'],
                dummy_template,
                dummy_hash,
                'HIGH'
            ))
            
            connection.commit()
            logger.info(f"✓ Admin user created: {Config.ADMIN['default_username']}")
            logger.warning("⚠ Please register admin face on first login!")
            return True
            
        except Error as e:
            logger.error(f"✗ Error creating admin user: {e}")
            connection.rollback()
            return False
        finally:
            cursor.close()
            connection.close()
    
    @staticmethod
    def create_triggers():
        """Create database triggers for automation"""
        connection = DatabaseSetup.get_connection()
        if not connection:
            return False
        
        cursor = connection.cursor()
        
        try:
            # Trigger to auto-unlock expired account locks
            logger.info("Creating triggers...")
            
            # Drop trigger if exists
            cursor.execute("DROP TRIGGER IF EXISTS auto_unlock_accounts")
            
            # Create trigger
            cursor.execute("""
                CREATE TRIGGER auto_unlock_accounts
                BEFORE UPDATE ON users
                FOR EACH ROW
                BEGIN
                    IF NEW.is_locked = 1 AND NEW.locked_until IS NOT NULL 
                       AND NEW.locked_until < NOW() THEN
                        SET NEW.is_locked = 0;
                        SET NEW.locked_until = NULL;
                    END IF;
                END
            """)
            
            connection.commit()
            logger.info("✓ Triggers created successfully")
            return True
            
        except Error as e:
            logger.error(f"✗ Error creating triggers: {e}")
            connection.rollback()
            return False
        finally:
            cursor.close()
            connection.close()
    
    @staticmethod
    def insert_sample_data():
        """Insert sample analytics data for testing"""
        connection = DatabaseSetup.get_connection()
        if not connection:
            return False
        
        cursor = connection.cursor()
        
        try:
            logger.info("Inserting sample analytics cache...")
            
            sample_metrics = [
                ('total_users', '0'),
                ('total_files', '0'),
                ('total_logins_today', '0'),
                ('success_rate_today', '0.00'),
                ('active_sessions', '0')
            ]
            
            for metric_name, metric_value in sample_metrics:
                cursor.execute("""
                    INSERT INTO analytics_cache (metric_name, metric_value)
                    VALUES (%s, %s)
                    ON DUPLICATE KEY UPDATE metric_value = %s
                """, (metric_name, metric_value, metric_value))
            
            connection.commit()
            logger.info("✓ Sample data inserted")
            return True
            
        except Error as e:
            logger.error(f"✗ Error inserting sample data: {e}")
            connection.rollback()
            return False
        finally:
            cursor.close()
            connection.close()
    
    @staticmethod
    def verify_setup():
        """Verify that all tables are created"""
        connection = DatabaseSetup.get_connection()
        if not connection:
            return False
        
        cursor = connection.cursor()
        
        try:
            required_tables = [
                'users', 'files', 'login_attempts', 'file_access_logs',
                'system_logs', 'analytics_cache', 'sessions'
            ]
            
            cursor.execute("SHOW TABLES")
            existing_tables = [table[0] for table in cursor.fetchall()]
            
            missing_tables = [table for table in required_tables if table not in existing_tables]
            
            if missing_tables:
                logger.error(f"✗ Missing tables: {', '.join(missing_tables)}")
                return False
            
            logger.info("✓ All required tables exist")
            
            # Check table row counts
            for table in required_tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                logger.info(f"  - {table}: {count} rows")
            
            return True
            
        except Error as e:
            logger.error(f"✗ Error verifying setup: {e}")
            return False
        finally:
            cursor.close()
            connection.close()
    
    @staticmethod
    def reset_database():
        """Drop and recreate all tables (WARNING: DESTRUCTIVE)"""
        connection = DatabaseSetup.get_connection()
        if not connection:
            return False
        
        cursor = connection.cursor()
        
        try:
            logger.warning("⚠ RESETTING DATABASE - ALL DATA WILL BE LOST!")
            
            # Disable foreign key checks
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            
            # Drop all tables
            tables = ['sessions', 'analytics_cache', 'system_logs', 
                     'file_access_logs', 'login_attempts', 'files', 'users']
            
            for table in tables:
                cursor.execute(f"DROP TABLE IF EXISTS {table}")
                logger.info(f"✓ Dropped table: {table}")
            
            # Re-enable foreign key checks
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            
            connection.commit()
            logger.info("✓ Database reset complete")
            return True
            
        except Error as e:
            logger.error(f"✗ Error resetting database: {e}")
            connection.rollback()
            return False
        finally:
            cursor.close()
            connection.close()


def setup_database(reset=False):
    """Main setup function"""
    print("\n" + "="*60)
    print("  FaceSecure Database Setup")
    print("="*60 + "\n")
    
    if reset:
        confirm = input("⚠ Are you sure you want to RESET the database? (yes/no): ")
        if confirm.lower() == 'yes':
            DatabaseSetup.reset_database()
        else:
            print("✗ Reset cancelled")
            return
    
    # Step 1: Create database
    print("\n[1/7] Creating database...")
    if not DatabaseSetup.create_database():
        print("✗ Failed to create database")
        sys.exit(1)
    
    # Step 2: Create tables
    print("\n[2/7] Creating tables...")
    if not DatabaseSetup.create_tables():
        print("✗ Failed to create tables")
        sys.exit(1)
    
    # Step 3: Create triggers
    print("\n[3/7] Creating triggers...")
    if not DatabaseSetup.create_triggers():
        print("⚠ Warning: Failed to create triggers (non-critical)")
    
    # Step 4: Create admin user
    print("\n[4/7] Creating admin user...")
    if not DatabaseSetup.create_admin_user():
        print("⚠ Warning: Failed to create admin user")
    
    # Step 5: Insert sample data
    print("\n[5/7] Inserting sample data...")
    if not DatabaseSetup.insert_sample_data():
        print("⚠ Warning: Failed to insert sample data")
    
    # Step 6: Verify setup
    print("\n[6/7] Verifying setup...")
    if not DatabaseSetup.verify_setup():
        print("✗ Setup verification failed")
        sys.exit(1)
    
    # Step 7: Test connection
    print("\n[7/7] Testing connection...")
    from database.db_connector import DatabaseConnector
    if DatabaseConnector.test_connection():
        print("✓ Connection test successful")
    else:
        print("✗ Connection test failed")
        sys.exit(1)
    
    print("\n" + "="*60)
    print("  ✓ Database setup completed successfully!")
    print("="*60 + "\n")
    print("Next steps:")
    print("1. Update config.py with your MySQL password")
    print("2. Run: python app.py")
    print("3. Register admin face on first login")
    print("\n")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='FaceSecure Database Setup')
    parser.add_argument('--reset', action='store_true', help='Reset database (WARNING: DESTRUCTIVE)')
    args = parser.parse_args()
    
    setup_database(reset=args.reset)