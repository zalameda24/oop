"""
Admin Blueprint
Handles admin dashboard, user management, leaderboard
"""
from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify, flash
from functools import wraps
from config import get_db_connection
from werkzeug.security import generate_password_hash
import mysql.connector
from datetime import datetime

# Import shared decorators
from .decorators import login_required, admin_required

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """Admin dashboard"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return render_template('dashboard_admin.html', user_count=0, active_users=0)
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT COUNT(*) as count FROM users')
        user_count = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM users WHERE status = %s', ('active',))
        active_users = cursor.fetchone()['count']
        
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        user_count = 0
        active_users = 0
    finally:
        cursor.close()
        conn.close()
    
    return render_template('dashboard_admin.html', 
                          user_count=user_count, 
                          active_users=active_users)

@admin_bp.route('/users')
@login_required
@admin_required
def users():
    """Admin users management"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return render_template('admin_users.html', users=[])
    
    cursor = conn.cursor(dictionary=True)
    search = request.args.get('search', '')
    
    try:
        if search:
            cursor.execute('''
                SELECT * FROM users 
                WHERE username LIKE %s OR email LIKE %s OR firstname LIKE %s OR lastname LIKE %s
                ORDER BY id DESC
            ''', (f'%{search}%', f'%{search}%', f'%{search}%', f'%{search}%'))
        else:
            cursor.execute('SELECT * FROM users ORDER BY id DESC')
        
        users = cursor.fetchall()
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        users = []
    finally:
        cursor.close()
        conn.close()
    
    return render_template('admin_users.html', users=users, search=search)

@admin_bp.route('/users/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_user_page():
    """Add new user page"""
    if request.method == 'POST':
        firstname = request.form.get('firstname')
        middlename = request.form.get('middlename', '')
        lastname = request.form.get('lastname')
        birthday = request.form.get('birthday')
        contact = request.form.get('contact')
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password', 'default123')
        
        if not all([firstname, lastname, email, username]):
            flash('All required fields must be filled', 'danger')
            return redirect(url_for('admin.add_user_page'))
        
        conn = get_db_connection()
        if conn is None:
            flash('Database connection error', 'danger')
            return redirect(url_for('admin.add_user_page'))
        
        cursor = conn.cursor()
        try:
            cursor.execute('SELECT * FROM users WHERE username = %s OR email = %s', (username, email))
            if cursor.fetchone():
                flash('Username or email already exists', 'danger')
                return redirect(url_for('admin.add_user_page'))
            
            hashed_password = generate_password_hash(password)
            
            cursor.execute('''
                INSERT INTO users (firstname, middlename, lastname, birthday, contact, email, username, password, usertype, status, game_enabled)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', (
                firstname,
                middlename,
                lastname,
                birthday if birthday else None,
                contact,
                email,
                username,
                hashed_password,
                'user',
                'active',
                True
            ))
            conn.commit()
            flash('User added successfully', 'success')
            return redirect(url_for('admin.users'))
        except mysql.connector.Error as err:
            flash(f'Database error: {err}', 'danger')
        finally:
            cursor.close()
            conn.close()
    
    return render_template('add_user.html')

@admin_bp.route('/users/<int:user_id>')
@login_required
@admin_required
def view_profile(user_id):
    """View user profile"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return redirect(url_for('admin.users'))
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT * FROM users WHERE id = %s', (user_id,))
        user = cursor.fetchone()
        
        if not user:
            flash('User not found', 'danger')
            return redirect(url_for('admin.users'))
        
        # Calculate age if birthday exists
        if user['birthday']:
            birth_date = user['birthday']
            today = datetime.now().date()
            age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
            user['age'] = age
        else:
            user['age'] = None
            
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        flash('Error loading user data', 'danger')
        return redirect(url_for('admin.users'))
    finally:
        cursor.close()
        conn.close()
    
    return render_template('admin_profile.html', user=user)

@admin_bp.route('/api/user/<int:user_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
@admin_required
def api_manage_user(user_id):
    """API for user management"""
    conn = get_db_connection()
    if conn is None:
        return jsonify({'error': 'Database connection error'}), 500
    
    cursor = conn.cursor(dictionary=True)
    
    try:
        if request.method == 'GET':
            cursor.execute('SELECT * FROM users WHERE id = %s', (user_id,))
            user = cursor.fetchone()
            if user:
                # Format birthday for input field
                if user['birthday']:
                    user['birthday'] = user['birthday'].strftime('%Y-%m-%d')
                return jsonify(user)
            return jsonify({'error': 'User not found'}), 404
        
        elif request.method == 'PUT':
            data = request.get_json()
            
            game_enabled = 1 if data.get('game_enabled') else 0
            birthday = data.get('birthday') if data.get('birthday') else None
            middlename = data.get('middlename', '') or ''
            contact = data.get('contact', '') or ''
            
            cursor.execute('''
                UPDATE users SET
                firstname = %s, middlename = %s, lastname = %s,
                birthday = %s, contact = %s, email = %s,
                status = %s, game_enabled = %s
                WHERE id = %s
            ''', (
                data.get('firstname', '').strip(),
                middlename.strip(),
                data.get('lastname', '').strip(),
                birthday,
                contact.strip(),
                data.get('email', '').strip(),
                data.get('status', 'active'),
                game_enabled,
                user_id
            ))
            conn.commit()
            
            if cursor.rowcount > 0:
                return jsonify({'message': 'User updated successfully', 'success': True}), 200
            return jsonify({'error': 'User not found'}), 404
        
        elif request.method == 'DELETE':
            cursor.execute('DELETE FROM users WHERE id = %s AND usertype != %s', (user_id, 'admin'))
            conn.commit()
            
            if cursor.rowcount > 0:
                return jsonify({'message': 'User deleted successfully', 'success': True}), 200
            return jsonify({'error': 'User not found or is admin'}), 404
    
    except mysql.connector.Error as err:
        conn.rollback()
        print(f"Database error: {err}")
        return jsonify({'error': f'Database error: {str(err)}'}), 500
    finally:
        cursor.close()
        conn.close()