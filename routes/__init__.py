"""
Routes Package Initialization
Exports all route blueprints
"""

from routes.auth import auth_bp
from routes.files import files_bp
from routes.admin import admin_bp

__all__ = [
    'auth_bp',
    'files_bp',
    'admin_bp'
]
