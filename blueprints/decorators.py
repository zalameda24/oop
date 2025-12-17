"""
Shared decorators for authentication and authorization
"""
from flask import session, redirect, url_for, flash
from functools import wraps

def login_required(f):
    """Decorator to check if user is logged in"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session or not session['loggedin']:
            flash('Please login first', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to check if user is admin"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session:
            flash('Please login first', 'warning')
            return redirect(url_for('auth.login'))
        
        if session.get('usertype') != 'admin':
            flash('Admin access required', 'danger')
            # Kung hindi admin, redirect base sa user type
            if session.get('usertype') == 'user':
                # Kung user, redirect sa user dashboard
                return redirect(url_for('user.dashboard'))
            # Kung wala usertype, balik sa login
            return redirect(url_for('auth.login'))
        
        return f(*args, **kwargs)
    return decorated_function

def user_required(f):
    """Decorator to check if user is regular user"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session:
            flash('Please login first', 'warning')
            return redirect(url_for('auth.login'))
        
        if session.get('usertype') != 'user':
            # Kung admin, redirect sa admin dashboard
            if session.get('usertype') == 'admin':
                return redirect(url_for('admin.dashboard'))
            # Kung wala usertype, balik sa login
            return redirect(url_for('auth.login'))
        
        return f(*args, **kwargs)
    return decorated_function