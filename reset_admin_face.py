#!/usr/bin/env python3
"""
Reset Admin Face Template
Allows admin to re-register their face
"""

import sys
import os
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.config import Config
from database.db_connector import DatabaseConnector

print("\n" + "="*60)
print("  Resetting Admin Face Template")
print("="*60 + "\n")

try:
    with DatabaseConnector.get_cursor() as cursor:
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
        
        print("✓ Admin face template reset successfully!")
        print("\nNow follow these steps:")
        print("1. Make sure your app is running: python app.py")
        print("2. Go to: http://localhost:5000/register")
        print("3. Enter username: admin")
        print("4. Enter email: admin@facesecure.com")
        print("5. Complete face enrollment (capture 5 frames)")
        print("6. After registration, go to: http://localhost:5000/login")
        print("7. Enter username: admin")
        print("8. Verify with your face")
        print("9. You'll be logged in as admin!")
        print("\n" + "="*60 + "\n")
        
except Exception as e:
    print(f"✗ Error: {e}")
    sys.exit(1)
