"""
Database Initialization Script
Creates all necessary tables for the IPT Project
Run this script first to set up your database
"""
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash


def init_database():
    """Initialize the complete database with all tables"""
    
    # Database configuration (update password if needed)
    db_config = {
        'host': 'localhost',
        'user': 'root',
        'password': '',  # UPDATE THIS with your MySQL password
    }
    
    connection = None
    try:
        # Connect to MySQL server (without database)
        print("🔌 Connecting to MySQL server...")
        connection = mysql.connector.connect(**db_config)
        
        if connection.is_connected():
            cursor = connection.cursor()
            
            # Create database
            print("📦 Creating database 'ipt_project'...")
            cursor.execute("CREATE DATABASE IF NOT EXISTS ipt_project")
            cursor.execute("USE ipt_project")
            print("✅ Database 'ipt_project' ready!")
            
            # Create users table
            print("\n👥 Creating 'users' table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL,
                    firstname VARCHAR(100) NOT NULL,
                    middlename VARCHAR(100),
                    lastname VARCHAR(100) NOT NULL,
                    birthday DATE,
                    age INT,
                    contact VARCHAR(20),
                    email VARCHAR(100) UNIQUE NOT NULL,
                    usertype ENUM('admin', 'user') DEFAULT 'user',
                    status ENUM('active', 'inactive') DEFAULT 'active',
                    game_enabled BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_username (username),
                    INDEX idx_email (email),
                    INDEX idx_usertype (usertype),
                    INDEX idx_status (status)
                )
            """)
            print("✅ 'users' table created!")
            
            # Create game_scores table
            print("\n🎮 Creating 'game_scores' table...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS game_scores (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(50) NOT NULL,
                    score INT NOT NULL DEFAULT 0,
                    level INT NOT NULL DEFAULT 1,
                    coins INT NOT NULL DEFAULT 0,
                    enemies INT NOT NULL DEFAULT 0,
                    deaths INT NOT NULL DEFAULT 0,
                    time INT NOT NULL DEFAULT 0,
                    date DATETIME NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_score (score DESC),
                    INDEX idx_name (name),
                    INDEX idx_date (date DESC)
                )
            """)
            print("✅ 'game_scores' table created!")
            
            # Insert default admin user
            print("\n🔐 Creating default admin account...")
            admin_password = generate_password_hash('Admin@123')
            
            cursor.execute("""
                INSERT INTO users 
                (username, password, firstname, lastname, email, usertype, status, game_enabled)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE username=username
            """, ('admin', admin_password, 'Admin', 'User', 'admin@example.com', 'admin', 'active', True))
            
            connection.commit()
            print("✅ Default admin created!")
            print("   Username: admin")
            print("   Password: Admin@123")
            print("   Email: admin@example.com")
            
            # Display summary
            print("\n" + "="*60)
            print("✨ DATABASE INITIALIZATION COMPLETE! ✨")
            print("="*60)
            print("\n📊 Tables Created:")
            print("   ✓ users - User accounts and authentication")
            print("   ✓ game_scores - Game statistics and leaderboard")
            
            print("\n🔑 Default Accounts:")
            print("   Admin: admin / Admin@123")
            
            print("\n🚀 Next Steps:")
            print("   1. Update MySQL password in app.py db_config")
            print("   2. Run your Flask application: python app.py")
            print("   3. Login with admin account to create more users")
            print("   4. Play the game and scores will be saved automatically!")
            print("\n" + "="*60)
            
            cursor.close()
            
    except Error as e:
        print(f"\n❌ Error: {e}")
        return False
        
    finally:
        if connection and connection.is_connected():
            connection.close()
            print("\n🔌 MySQL connection closed")
    
    return True


if __name__ == "__main__":
    print("="*60)
    print("🎮 IPT PROJECT - DATABASE INITIALIZATION")
    print("="*60)
    print("\nThis script will:")
    print("  • Create the 'ipt_project' database")
    print("  • Create 'users' table for authentication")
    print("  • Create 'game_scores' table for game statistics")
    print("  • Create default admin account")
    print("\n⚠️  Make sure MySQL is running!")
    print("="*60)
    
    input("\nPress Enter to continue...")
    
    if init_database():
        print("\n✅ SUCCESS! Your database is ready to use.")
    else:
        print("\n❌ FAILED! Please check the error messages above.")
