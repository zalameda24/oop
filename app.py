from flask import Flask, render_template, session, redirect, url_for, request, flash
from flask_session import Session
from config import APP_CONFIG, get_db_connection
from werkzeug.security import generate_password_hash
import mysql.connector
import subprocess
import sys
import os
from pathlib import Path
from datetime import timedelta

from blueprints import auth_bp, admin_bp, user_bp, game_bp

app = Flask(__name__)

# ===== DITO ILALAGAY ANG SESSION CONFIGURATION =====
app.secret_key = 'ipt-project-2024-strong-secret-key-change-in-production'  # Palitan mo to!
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_PERMANENT'] = False
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(minutes=30)  # 30 minutes timeout
app.config['SESSION_COOKIE_NAME'] = 'ipt_project_session'
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True kapag naka-HTTPS ka na
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

Session(app)

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(user_bp)
app.register_blueprint(game_bp)

# ===== DITO ILALAGAY ANG GLOBAL CHECK PARA MA-REDIRECT KAPAG NAKA-LOGIN NA =====
@app.before_request
def check_if_logged_in():
    """Redirect logged-in users away from login/register pages"""
    if 'loggedin' in session and session['loggedin']:
        # List of routes na hindi dapat ma-access kapag naka-login na
        restricted_routes = ['auth.login', 'auth.register', 'auth.verify_otp']
        
        if request.endpoint in restricted_routes:
            # Redirect to appropriate dashboard
            if session.get('usertype') == 'admin':
                flash('You are already logged in as admin', 'info')
                return redirect(url_for('admin.dashboard'))
            else:
                flash('You are already logged in', 'info')
                return redirect(url_for('user.dashboard'))

# Add missing routes that are referenced in templates
@app.route('/admin/users')
def admin_users():
    """Redirect to admin users management"""
    return redirect(url_for('admin.users'))

@app.route('/admin/profile/<int:user_id>')
def admin_profile(user_id):
    """Admin view user profile"""
    return redirect(url_for('admin.view_profile', user_id=user_id))

@app.route('/admin/add-user')
def add_user():
    """Add new user page"""
    return redirect(url_for('admin.add_user_page'))

@app.route('/leaderboard')
def leaderboard():
    """Public leaderboard page"""
    return redirect(url_for('user.leaderboard'))

@app.route('/play-game')
def play_game():
    """Play game page"""
    if 'loggedin' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('auth.login'))
    
    # Check if user has game access
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return redirect(url_for('user.dashboard'))
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT game_enabled FROM users WHERE id = %s', (session['user_id'],))
        user = cursor.fetchone()
        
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
    
    return render_template('play_game.html')

@app.route('/play_retro')
def play_retro():
    """Play Retro Platformer game"""
    if 'loggedin' not in session:
        flash('Please login first', 'warning')
        return redirect(url_for('auth.login'))
    
    # Check if user has game access
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return redirect(url_for('user.dashboard'))
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT * FROM users WHERE id = %s', (session['user_id'],))
        user = cursor.fetchone()
        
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
    
    # Launch the game with username passed as command line argument
    try:
        game_path = os.path.join(os.path.dirname(__file__), 'game', 'retro_platformer.py')
        username = user['username']
        
        # Launch the game as a separate process with username as argument
        subprocess.Popen([sys.executable, game_path, username])
        flash(f'Retro Platformer launching for {username}!', 'success')
    except Exception as e:
        print(f"Error launching game: {e}")
        flash(f'Error launching game: {str(e)}', 'danger')
    
    return redirect(url_for('user.dashboard'))

@app.route('/admin/dashboard')
def admin_dashboard():
    """Admin dashboard"""
    return redirect(url_for('admin.dashboard'))

@app.route('/user/dashboard')
def user_dashboard():
    """User dashboard"""
    return redirect(url_for('user.dashboard'))

@app.route('/profile')
def profile():
    """User profile"""
    return redirect(url_for('user.profile'))

@app.route('/login')
def login():
    """Login page"""
    return redirect(url_for('auth.login'))

@app.route('/register')
def register():
    """Register page"""
    return redirect(url_for('auth.register'))

@app.route('/logout')
def logout():
    """Logout user"""
    return redirect(url_for('auth.logout'))

def init_database():
    """Initialize database tables if they don't exist"""
    print("🔄 Initializing database...")
    conn = get_db_connection()
    if conn is None:
        print("❌ Failed to connect to database for initialization!")
        return False
    
    cursor = conn.cursor()
    try:
        # Create users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                firstname VARCHAR(100) NOT NULL,
                middlename VARCHAR(100),
                lastname VARCHAR(100) NOT NULL,
                birthday DATE,
                contact VARCHAR(20),
                email VARCHAR(100) UNIQUE NOT NULL,
                username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                usertype ENUM('admin', 'user') DEFAULT 'user',
                status ENUM('active', 'inactive') DEFAULT 'active',
                game_enabled BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        print("✅ Users table ready")
        
        # Create game_scores table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS game_scores (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(50) NOT NULL,
                score INT NOT NULL,
                level INT DEFAULT 1,
                coins INT DEFAULT 0,
                enemies INT DEFAULT 0,
                deaths INT DEFAULT 0,
                time INT DEFAULT 0,
                date DATETIME DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_name (name),
                INDEX idx_score (score)
            )
        """)
        print("✅ Game scores table ready")
        
        # Create game_saves table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS game_saves (
                username VARCHAR(50) NOT NULL,
                level INT DEFAULT 1,
                score INT DEFAULT 0,
                coins_collected INT DEFAULT 0,
                enemies_defeated INT DEFAULT 0,
                lives INT DEFAULT 3,
                total_deaths INT DEFAULT 0,
                time_played INT DEFAULT 0,
                save_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (username)
            )
        """)
        print("✅ Game saves table ready")
        
        # Check if default admin exists
        cursor.execute("SELECT * FROM users WHERE username = 'admin'")
        if not cursor.fetchone():
            admin_password = generate_password_hash('Admin@123')
            cursor.execute('''
                INSERT INTO users (firstname, middlename, lastname, email, username, password, usertype, status, game_enabled)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', ('Admin', '', 'User', 'admin@example.com', 'admin', admin_password, 'admin', 'active', True))
            print("✅ Default admin created (username: admin, password: Admin@123)")
        
        conn.commit()
        print("✅ Database initialization complete!")
        return True
        
    except mysql.connector.Error as err:
        print(f"❌ Database initialization error: {err}")
        return False
    finally:
        cursor.close()
        conn.close()

@app.route('/')
def index():
    """Home page"""
    if 'loggedin' in session and session['loggedin']:
        if session.get('usertype') == 'admin':
            return redirect(url_for('admin.dashboard'))
        else:
            return redirect(url_for('user.dashboard'))
    
    return render_template('index.html')

if __name__ == '__main__':
    init_database()
    
    print("\n" + "="*50)
    print("🚀 Starting Flask Application")
    print("="*50)
    print("📍 Server running on: http://127.0.0.1:5000")
    print("🔐 Default admin: username='admin', password='Admin@123'")
    print("🎮 Game available at: /play_retro")
    print("="*50 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)