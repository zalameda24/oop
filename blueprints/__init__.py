"""
Blueprints package initialization
"""
from flask import Blueprint

# Import all blueprints
from .auth import auth_bp
from .admin import admin_bp
from .user import user_bp
from .game import game_bp

# Import shared decorators
from .decorators import login_required, admin_required

# Export all blueprints
__all__ = ['auth_bp', 'admin_bp', 'user_bp', 'game_bp', 'login_required', 'admin_required']