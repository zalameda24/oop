"""
Game Blueprint
Handles game-related API endpoints and score management
"""
from flask import Blueprint, request, session, jsonify
from config import get_db_connection
import mysql.connector

# Import shared decorators
from .decorators import login_required, admin_required

game_bp = Blueprint('game', __name__, url_prefix='/api')

@game_bp.route('/user/<int:user_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
@admin_required
def manage_user(user_id):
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
            return jsonify({'message': 'User updated successfully', 'success': True}), 200
        
        elif request.method == 'DELETE':
            cursor.execute('DELETE FROM users WHERE id = %s AND usertype = %s', (user_id, 'user'))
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

@game_bp.route('/game-score', methods=['POST'])
@login_required
def submit_score():
    """Submit game score"""
    data = request.get_json()
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({'error': 'Database connection error'}), 500
    
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO game_scores (name, score, coins_collected, enemies_defeated, time_played, level_reached)
            VALUES (%s, %s, %s, %s, %s, %s)
        ''', (
            session['username'],
            data.get('score', 0),
            data.get('coins_collected', 0),
            data.get('enemies_defeated', 0),
            data.get('time_played', 0),
            data.get('level_reached', 1)
        ))
        conn.commit()
        return jsonify({'message': 'Score submitted successfully', 'success': True}), 200
    except mysql.connector.Error as err:
        return jsonify({'error': f'Database error: {str(err)}'}), 500
    finally:
        cursor.close()
        conn.close()