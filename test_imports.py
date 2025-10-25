#!/usr/bin/env python3
"""
Test script to verify all imports work correctly
"""

import sys
import os

print("=" * 60)
print("Testing FaceSecure Imports")
print("=" * 60)
print()

# Test 1: Config import
print("[1/5] Testing Config import...")
try:
    from database.config import Config
    print("✓ Config imported successfully")
    print(f"  - UPLOAD_FOLDER: {Config.UPLOAD_FOLDER}")
    print(f"  - STATIC_FOLDER: {Config.STATIC_FOLDER}")
    print(f"  - TEMPLATE_FOLDER: {Config.TEMPLATE_FOLDER}")
except Exception as e:
    print(f"✗ Config import failed: {e}")
    sys.exit(1)

print()

# Test 2: Database connector import
print("[2/5] Testing Database Connector import...")
try:
    from database.db_connector import DatabaseConnector
    print("✓ DatabaseConnector imported successfully")
except Exception as e:
    print(f"✗ DatabaseConnector import failed: {e}")
    sys.exit(1)

print()

# Test 3: Utils imports
print("[3/5] Testing Utils imports...")
try:
    from utils import (
        detect_face,
        enroll_face,
        verify_face,
        encrypt_file,
        decrypt_file,
        is_allowed_file,
        assess_quality,
        detect_liveness
    )
    print("✓ All utils imported successfully")
except Exception as e:
    print(f"✗ Utils import failed: {e}")
    sys.exit(1)

print()

# Test 4: Routes imports
print("[4/5] Testing Routes imports...")
try:
    from routes import auth_bp, files_bp, admin_bp
    print("✓ All routes imported successfully")
except Exception as e:
    print(f"✗ Routes import failed: {e}")
    sys.exit(1)

print()

# Test 5: Flask app import
print("[5/5] Testing Flask app import...")
try:
    from app import app
    print("✓ Flask app imported successfully")
except Exception as e:
    print(f"✗ Flask app import failed: {e}")
    sys.exit(1)

print()
print("=" * 60)
print("✓ All imports successful!")
print("=" * 60)
print()
print("You can now run the application with:")
print("  python run.py")
print("  or")
print("  python app.py")
