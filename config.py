"""
Configuration file for the IPT Project
Centralized database and application settings
"""
import mysql.connector
from mysql.connector import Error

# Database Configuration
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  # Change this to your MySQL password
    'database': 'ipt_project'
}

# Email Configuration (for OTP)
SMTP_CONFIG = {
    'server': 'smtp.gmail.com',
    'port': 587,
    'sender_email': 'johnrevzalameda@gmail.com',  # Change this
    'sender_password': 'cjjf xurx hsfy atad'    # Change this (use App Password)
}

# Application Configuration
APP_CONFIG = {
    'secret_key': 'ipt-project-secret-key-2024-change-in-production',
    'session_type': 'filesystem',
    'debug': True  # Set to False in production
}


def get_db_connection():
    """
    Create and return a database connection
    
    Returns:
        connection object if successful, None otherwise
    """
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as err:
        print(f"❌ Database Error: {err}")
        return None

def initialize_database():
    """Create the database if it doesn't exist"""
    try:
        # Connect without specifying database
        config = DB_CONFIG.copy()
        database_name = config.pop('database')
        
        connection = mysql.connector.connect(**config)
        cursor = connection.cursor()
        
        # Create database if not exists
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database_name}")
        print(f"✅ Database '{database_name}' ready!")
        
        cursor.close()
        connection.close()
        return True
        
    except Error as err:
        print(f"❌ Database initialization error: {err}")
        return False


def test_db_connection():
    """Test database connection"""
    print("🔌 Testing database connection...")
    connection = get_db_connection()
    
    if connection and connection.is_connected():
        db_info = connection.get_server_info()
        print(f"✅ Connected to MySQL Server version {db_info}")
        
        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE()")
        database = cursor.fetchone()
        print(f"✅ Using database: {database[0]}")
        
        cursor.close()
        connection.close()
        print("✅ Database connection test successful!")
        return True
    else:
        print("❌ Failed to connect to database!")
        return False


if __name__ == "__main__":
    # Test the configuration
    initialize_database()
    test_db_connection()