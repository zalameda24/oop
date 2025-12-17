"""
Authentication Blueprint
Handles login, register, logout, OTP verification
"""
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import random
import string
from config import get_db_connection, SMTP_CONFIG
import mysql.connector
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

auth_bp = Blueprint('auth', __name__)

def send_otp_email(email, otp):
    """Send OTP to user email"""
    try:
        msg = MIMEMultipart()
        msg['From'] = SMTP_CONFIG['sender_email']
        msg['To'] = email
        msg['Subject'] = 'Your OTP Verification Code'
        
        body = f"""
        <html>
            <body>
                <h2>Email Verification</h2>
                <p>Your OTP code is: <strong>{otp}</strong></p>
                <p>This code will expire in 10 minutes.</p>
                <p>If you didn't request this, please ignore this email.</p>
            </body>
        </html>
        """
        
        msg.attach(MIMEText(body, 'html'))
        
        with smtplib.SMTP(SMTP_CONFIG['server'], SMTP_CONFIG['port']) as server:
            server.starttls()
            server.login(SMTP_CONFIG['sender_email'], SMTP_CONFIG['sender_password'])
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"Email Error: {e}")
        return False

def generate_otp():
    """Generate a 6-digit OTP"""
    return ''.join(random.choices(string.digits, k=6))

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Username and password are required', 'danger')
            return redirect(url_for('auth.login'))
        
        conn = get_db_connection()
        if conn is None:
            flash('Database connection error', 'danger')
            return redirect(url_for('auth.login'))
        
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute('SELECT * FROM users WHERE username = %s', (username,))
            user = cursor.fetchone()
            
            if user and check_password_hash(user['password'], password):
                if user['status'] == 'inactive':
                    flash('Your account is inactive. Please contact admin.', 'warning')
                    return redirect(url_for('auth.login'))
                
                session['loggedin'] = True
                session['username'] = user['username']
                session['usertype'] = user['usertype']
                session['user_id'] = user['id']
                session['firstname'] = user['firstname']
                
                if user['usertype'] == 'admin':
                    flash(f'Welcome Admin {user["firstname"]}!', 'success')
                    return redirect(url_for('admin.dashboard'))
                else:
                    flash(f'Welcome {user["firstname"]}!', 'success')
                    return redirect(url_for('user.dashboard'))
            else:
                flash('Invalid username or password', 'danger')
        except mysql.connector.Error as err:
            flash(f'Database error: {err}', 'danger')
        finally:
            cursor.close()
            conn.close()
    
    return render_template('login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Register new user"""
    if request.method == 'POST':
        firstname = request.form.get('firstname', '').strip()
        middlename = request.form.get('middlename', '').strip()
        lastname = request.form.get('lastname', '').strip()
        birthday = request.form.get('birthday', '').strip()
        contact = request.form.get('contact', '').strip()
        email = request.form.get('email', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validation - Check if all required fields are filled
        if not firstname:
            flash('First name is required', 'danger')
            return redirect(url_for('auth.register'))
        
        if not lastname:
            flash('Last name is required', 'danger')
            return redirect(url_for('auth.register'))
        
        if not birthday:
            flash('Birthday is required', 'danger')
            return redirect(url_for('auth.register'))
        
        if not contact:
            flash('Contact number is required', 'danger')
            return redirect(url_for('auth.register'))
        
        # Validate contact number - must be digits only and max 11 characters
        if not contact.isdigit():
            flash('Contact number must contain only numbers', 'danger')
            return redirect(url_for('auth.register'))
        
        if len(contact) > 11:
            flash('Contact number must not exceed 11 digits', 'danger')
            return redirect(url_for('auth.register'))
        
        if not email:
            flash('Email is required', 'danger')
            return redirect(url_for('auth.register'))
        
        if not username:
            flash('Username is required', 'danger')
            return redirect(url_for('auth.register'))
        
        if not password:
            flash('Password is required', 'danger')
            return redirect(url_for('auth.register'))
        
        if not confirm_password:
            flash('Please confirm your password', 'danger')
            return redirect(url_for('auth.register'))
        
        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return redirect(url_for('auth.register'))
        
        if len(password) < 6:
            flash('Password must be at least 6 characters', 'danger')
            return redirect(url_for('auth.register'))
        
        conn = get_db_connection()
        if conn is None:
            flash('Database connection error', 'danger')
            return redirect(url_for('auth.register'))
        
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute('SELECT * FROM users WHERE username = %s OR email = %s', (username, email))
            if cursor.fetchone():
                flash('Username or email already exists', 'danger')
                return redirect(url_for('auth.register'))
            
            # Generate and send OTP
            otp = generate_otp()
            otp_expiry = datetime.now() + timedelta(minutes=10)
            
            if send_otp_email(email, otp):
                session['temp_user'] = {
                    'firstname': firstname,
                    'middlename': middlename,
                    'lastname': lastname,
                    'birthday': birthday,
                    'contact': contact,
                    'email': email,
                    'username': username,
                    'password': generate_password_hash(password)
                }
                session['otp'] = otp
                session['otp_expiry'] = otp_expiry.isoformat()
                session['otp_attempts'] = 0
                
                flash('OTP sent to your email', 'success')
                return redirect(url_for('auth.verify_otp'))
            else:
                flash('Failed to send OTP. Please try again.', 'danger')
        except mysql.connector.Error as err:
            flash(f'Database error: {err}', 'danger')
        finally:
            cursor.close()
            conn.close()
    
    return render_template('register.html')

@auth_bp.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    """Verify OTP and complete registration"""
    if 'temp_user' not in session:
        flash('Please register first', 'warning')
        return redirect(url_for('auth.register'))
    
    if request.method == 'POST':
        otp_input = request.form.get('otp')
        
        if datetime.fromisoformat(session['otp_expiry']) < datetime.now():
            flash('OTP has expired', 'danger')
            session.clear()
            return redirect(url_for('auth.register'))
        
        if session['otp_attempts'] > 3:
            flash('Too many attempts. Please register again.', 'danger')
            session.clear()
            return redirect(url_for('auth.register'))
        
        if otp_input == session['otp']:
            conn = get_db_connection()
            if conn is None:
                flash('Database connection error', 'danger')
                return redirect(url_for('auth.register'))
            
            cursor = conn.cursor()
            try:
                user = session['temp_user']
                cursor.execute('''
                    INSERT INTO users (firstname, middlename, lastname, birthday, contact, email, username, password, usertype, status, game_enabled)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ''', (
                    user['firstname'],
                    user['middlename'],
                    user['lastname'],
                    user['birthday'],
                    user['contact'],
                    user['email'],
                    user['username'],
                    user['password'],
                    'user',
                    'active',
                    True
                ))
                conn.commit()
                
                flash('Account created successfully! Please login.', 'success')
                session.clear()
                return redirect(url_for('auth.login'))
            except mysql.connector.Error as err:
                flash(f'Database error: {err}', 'danger')
            finally:
                cursor.close()
                conn.close()
        else:
            session['otp_attempts'] = session.get('otp_attempts', 0) + 1
            flash('Invalid OTP', 'danger')
    
    return render_template('verify_otp.html')

@auth_bp.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('auth.login'))
