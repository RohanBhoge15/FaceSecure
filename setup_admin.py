#!/usr/bin/env python3
"""
Admin Setup Script
Allows you to register admin face or reset admin account
"""

import sys
import os
import numpy as np

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.config import Config
from database.db_connector import DatabaseConnector

def reset_admin_account():
    """Reset admin account to allow re-registration"""
    try:
        print("\n" + "="*60)
        print("  Resetting Admin Account")
        print("="*60 + "\n")
        
        with DatabaseConnector.get_cursor() as cursor:
            # Check if admin exists
            cursor.execute("SELECT id FROM users WHERE username = %s", (Config.ADMIN['default_username'],))
            admin = cursor.fetchone()
            
            if not admin:
                print("✗ Admin user not found in database")
                return False
            
            # Create dummy template
            dummy_template = np.zeros(164, dtype=np.float32).tobytes()
            dummy_hash = "admin_placeholder_hash"
            
            # Reset admin account
            cursor.execute("""
                UPDATE users 
                SET face_template = %s,
                    template_hash = %s,
                    quality_score = 'MEDIUM',
                    is_active = 1,
                    is_locked = 0,
                    locked_until = NULL
                WHERE username = %s
            """, (dummy_template, dummy_hash, Config.ADMIN['default_username']))
            
            print("✓ Admin account reset successfully")
            print("\nNext steps:")
            print("1. Go to: http://localhost:5000/register")
            print("2. Enter username: admin")
            print("3. Enter email: admin@facesecure.com")
            print("4. Complete face enrollment (capture 5 frames)")
            print("5. Then login with face verification")
            print("\n" + "="*60 + "\n")
            
            return True
            
    except Exception as e:
        print(f"✗ Error resetting admin account: {e}")
        return False


def delete_admin_and_recreate():
    """Delete admin user and recreate with dummy template"""
    try:
        print("\n" + "="*60)
        print("  Recreating Admin Account")
        print("="*60 + "\n")
        
        with DatabaseConnector.get_cursor() as cursor:
            # Delete admin if exists
            cursor.execute("DELETE FROM users WHERE username = %s", (Config.ADMIN['default_username'],))
            print("✓ Old admin account deleted")
            
            # Create new admin with dummy template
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
                'MEDIUM'
            ))
            
            print("✓ New admin account created")
            print("\nNext steps:")
            print("1. Go to: http://localhost:5000/register")
            print("2. Enter username: admin")
            print("3. Enter email: admin@facesecure.com")
            print("4. Complete face enrollment (capture 5 frames)")
            print("5. Then login with face verification")
            print("\n" + "="*60 + "\n")
            
            return True
            
    except Exception as e:
        print(f"✗ Error recreating admin account: {e}")
        return False


def check_admin_status():
    """Check current admin account status"""
    try:
        print("\n" + "="*60)
        print("  Admin Account Status")
        print("="*60 + "\n")
        
        with DatabaseConnector.get_cursor() as cursor:
            cursor.execute("""
                SELECT id, username, email, quality_score, is_active, is_locked, created_at, last_login
                FROM users 
                WHERE username = %s
            """, (Config.ADMIN['default_username'],))
            
            admin = cursor.fetchone()
            
            if not admin:
                print("✗ Admin user not found in database")
                print("\nYou need to run database setup first:")
                print("  python database/db_setup.py")
                return False
            
            print(f"Username: {admin['username']}")
            print(f"Email: {admin['email']}")
            print(f"Quality Score: {admin['quality_score']}")
            print(f"Active: {'Yes' if admin['is_active'] else 'No'}")
            print(f"Locked: {'Yes' if admin['is_locked'] else 'No'}")
            print(f"Created: {admin['created_at']}")
            print(f"Last Login: {admin['last_login'] if admin['last_login'] else 'Never'}")
            
            print("\n" + "="*60 + "\n")
            return True
            
    except Exception as e:
        print(f"✗ Error checking admin status: {e}")
        return False


def main():
    """Main menu"""
    print("\n" + "="*60)
    print("  FaceSecure Admin Setup")
    print("="*60)
    print("\nOptions:")
    print("1. Check admin account status")
    print("2. Reset admin account (keep existing, just reset face)")
    print("3. Delete and recreate admin account")
    print("4. Exit")
    print("\n" + "="*60)
    
    choice = input("\nSelect option (1-4): ").strip()
    
    if choice == '1':
        check_admin_status()
    elif choice == '2':
        reset_admin_account()
    elif choice == '3':
        confirm = input("\n⚠ This will delete the admin account. Continue? (yes/no): ").strip().lower()
        if confirm == 'yes':
            delete_admin_and_recreate()
        else:
            print("✗ Cancelled")
    elif choice == '4':
        print("Exiting...")
        sys.exit(0)
    else:
        print("✗ Invalid option")
        sys.exit(1)


if __name__ == "__main__":
    main()
