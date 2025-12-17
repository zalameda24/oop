"""
User Blueprint
Handles user dashboard, profile management
"""
from flask import Blueprint, render_template, request, session, redirect, url_for, flash, jsonify
from config import get_db_connection
import mysql.connector
from datetime import datetime

# Import shared decorator
from .decorators import login_required, user_required

user_bp = Blueprint('user', __name__, url_prefix='/user')

@user_bp.route('/dashboard')
@login_required
@user_required
def dashboard():
    """User dashboard"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return render_template('dashboard_user.html', user=None, games=[])
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT * FROM users WHERE id = %s', (session['user_id'],))
        user = cursor.fetchone()
        
        # Only one game - Retro Platformer
        games = [
            {
                'id': 1, 
                'name': 'Retro Platformer', 
                'description': 'Classic platformer game with coins and enemies. Collect coins, defeat enemies, and complete levels!',
                'enabled': user['game_enabled'] if user else True
            }
        ]
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        games = []
        user = None
    finally:
        cursor.close()
        conn.close()
    
    return render_template('dashboard_user.html', user=user, games=games)

@user_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@user_required
def profile():
    """User profile page"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return redirect(url_for('user.dashboard'))
    
    cursor = conn.cursor(dictionary=True)
    
    try:
        if request.method == 'POST':
            firstname = request.form.get('firstname')
            middlename = request.form.get('middlename', '')
            lastname = request.form.get('lastname')
            birthday = request.form.get('birthday')
            contact = request.form.get('contact')
            
            if not all([firstname, lastname, contact]):
                flash('All required fields must be filled', 'danger')
                return redirect(url_for('user.profile'))
            
            cursor.execute('''
                UPDATE users SET
                firstname = %s, middlename = %s, lastname = %s,
                birthday = %s, contact = %s
                WHERE id = %s
            ''', (firstname, middlename, lastname, birthday, contact, session['user_id']))
            
            conn.commit()
            session['firstname'] = firstname
            flash('Profile updated successfully', 'success')
            return redirect(url_for('user.profile'))
        
        cursor.execute('SELECT * FROM users WHERE id = %s', (session['user_id'],))
        user = cursor.fetchone()
        
        if user and user['birthday']:
            birth_date = user['birthday']
            today = datetime.now().date()
            age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
            user['age'] = age
        else:
            user['age'] = None
    
    except mysql.connector.Error as err:
        flash(f'Database error: {err}', 'danger')
        user = None
    finally:
        cursor.close()
        conn.close()
    
    return render_template('profile.html', user=user)

@user_bp.route('/leaderboard')
@login_required
def leaderboard():
    """Game leaderboard"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return render_template('leaderboard.html', leaders=[])
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('''
            SELECT 
                u.id,
                u.username,
                u.firstname,
                u.lastname,
                MAX(gs.score) as highest_score,
                MAX(gs.level_reached) as highest_level,
                SUM(gs.coins_collected) as total_coins,
                COUNT(gs.id) as total_games_played
            FROM users u
            LEFT JOIN game_scores gs ON u.username = gs.name
            WHERE u.status = 'active'
            GROUP BY u.id, u.username, u.firstname, u.lastname
            ORDER BY highest_score DESC
            LIMIT 50
        ''')
        
        scores = cursor.fetchall()
        
        # Convert to list with rank
        leaders = []
        for rank, score in enumerate(scores, 1):
            leaders.append((rank, {
                'username': score['username'],
                'firstname': score['firstname'],
                'lastname': score['lastname'],
                'highest_score': score['highest_score'] or 0,
                'highest_level': score['highest_level'] or 1,
                'total_coins': score['total_coins'] or 0,
                'total_games_played': score['total_games_played'] or 0
            }))
            
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        leaders = []
    finally:
        cursor.close()
        conn.close()
    
    return render_template('leaderboard.html', leaders=leaders)

@user_bp.route('/play_retro_platformer')
@login_required
@user_required
def play_retro_platformer():
    """Play the Retro Platformer game"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return redirect(url_for('user.dashboard'))
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT * FROM users WHERE id = %s', (session['user_id'],))
        user = cursor.fetchone()
        
        # Check if user has game access
        if not user or not user.get('game_enabled'):
            flash('Game access is disabled. Please contact an administrator.', 'warning')
            return redirect(url_for('user.dashboard'))
            
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        flash('Database error', 'danger')
        return redirect(url_for('user.dashboard'))
    finally:
        cursor.close()
        conn.close()
    
    # Redirect to the retro_platformer.py game file
    # This assumes retro_platformer.py is in the blueprints/game folder
    # and is accessible via a route or can be run directly
    return render_template('game_retro.html', user=user)

@user_bp.route('/api/save_score', methods=['POST'])
@login_required
@user_required
def save_score():
    """Save game score to database"""
    if not request.is_json:
        return jsonify({'success': False, 'message': 'Invalid request'}), 400
    
    data = request.get_json()
    score = data.get('score', 0)
    coins = data.get('coins', 0)
    level = data.get('level', 1)
    game_name = data.get('game_name', 'retro_platformer')
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({'success': False, 'message': 'Database error'}), 500
    
    cursor = conn.cursor(dictionary=True)
    try:
        # Get user info
        cursor.execute('SELECT username FROM users WHERE id = %s', (session['user_id'],))
        user = cursor.fetchone()
        
        # Insert score
        cursor.execute('''
            INSERT INTO game_scores 
            (name, score, coins_collected, level_reached, game_name, created_at)
            VALUES (%s, %s, %s, %s, %s, NOW())
        ''', (user['username'], score, coins, level, game_name))
        
        conn.commit()
        return jsonify({'success': True, 'message': 'Score saved!'})
        
    except mysql.connector.Error as err:
        print(f"Error saving score: {err}")
        return jsonify({'success': False, 'message': 'Database error'}), 500
    finally:
        cursor.close()
        conn.close()