"""
Database Initialization Script - ULTIMATE FIXED VERSION
Creates all necessary tables for the RETRO PLATFORMER game with MySQL
Run this script first to set up your database correctly
"""
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def init_database():
    """Initialize the complete database with all tables - ULTIMATE FIXED VERSION"""
    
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
            
            # Clean up old tables if they exist
            print("\n🧹 Cleaning up old tables...")
            try:
                cursor.execute("DROP TABLE IF EXISTS game_leaderboard")
                print("   Dropped old game_leaderboard table")
            except:
                pass
            
            try:
                cursor.execute("DROP VIEW IF EXISTS game_leaderboard")
                print("   Dropped old game_leaderboard view")
            except:
                pass
            
            try:
                cursor.execute("DROP TABLE IF EXISTS game_scores")
                print("   Dropped old game_scores table")
            except:
                pass
            
            try:
                cursor.execute("DROP TABLE IF EXISTS game_saves")
                print("   Dropped old game_saves table")
            except:
                pass
            
            try:
                cursor.execute("DROP TABLE IF EXISTS game_progress")
                print("   Dropped old game_progress table")
            except:
                pass
            
            try:
                cursor.execute("DROP TABLE IF EXISTS game_save_state")
                print("   Dropped old game_save_state table")
            except:
                pass
            
            print("✅ Cleanup complete!")
            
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
            
            # Create game_scores table - FIXED VERSION
            print("\n🎮 Creating 'game_scores' table (leaderboard)...")
            cursor.execute("""
                CREATE TABLE game_scores (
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
            
            # Create game_saves table - FIXED VERSION
            print("\n💾 Creating 'game_saves' table...")
            cursor.execute("""
                CREATE TABLE game_saves (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(50) NOT NULL,
                    level INT NOT NULL DEFAULT 1,
                    score INT NOT NULL DEFAULT 0,
                    coins_collected INT NOT NULL DEFAULT 0,
                    enemies_defeated INT NOT NULL DEFAULT 0,
                    lives INT NOT NULL DEFAULT 3,
                    total_deaths INT NOT NULL DEFAULT 0,
                    time_played INT NOT NULL DEFAULT 0,
                    save_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY unique_user_save (username),
                    INDEX idx_username (username),
                    INDEX idx_save_time (save_time DESC)
                )
            """)
            print("✅ 'game_saves' table created!")
            
            # Create game_progress table (for analytics)
            print("\n📊 Creating 'game_progress' table...")
            cursor.execute("""
                CREATE TABLE game_progress (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT,
                    current_level INT DEFAULT 1,
                    completion_time INT DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_user_id (user_id),
                    INDEX idx_current_level (current_level)
                )
            """)
            print("✅ 'game_progress' table created!")
            
            # Create game_leaderboard view
            print("\n🏆 Creating 'game_leaderboard' view...")
            try:
                cursor.execute("""
                    CREATE VIEW game_leaderboard AS
                    SELECT 
                        ROW_NUMBER() OVER (ORDER BY score DESC) as rank,
                        name as username,
                        score,
                        level,
                        coins,
                        enemies,
                        deaths,
                        time,
                        DATE_FORMAT(date, '%Y-%m-%d %H:%i') as date_formatted
                    FROM game_scores
                    ORDER BY score DESC
                    LIMIT 100
                """)
                print("✅ 'game_leaderboard' view created!")
            except Error as e:
                print(f"⚠️  Could not create view (non-critical): {e}")
                print("   Proceeding without view...")
            
            # Insert default admin user
            print("\n🔐 Creating default admin account...")
            admin_password = generate_password_hash('admin123')
            
            try:
                cursor.execute("""
                    INSERT INTO users 
                    (username, password, firstname, lastname, email, usertype, status, game_enabled)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """, ('admin', admin_password, 'Admin', 'User', 'admin@example.com', 'admin', 'active', True))
                print("✅ Default admin created!")
            except Error as e:
                if "Duplicate entry" in str(e):
                    print("✅ Admin user already exists!")
                else:
                    print(f"⚠️  Could not create admin: {e}")
            
            connection.commit()
            
            print("\n📝 Admin Credentials:")
            print("   Username: admin")
            print("   Password: admin123")
            print("   Email: admin@example.com")
            
            # Add some sample game scores for testing
            print("\n🎮 Adding sample game scores...")
            sample_scores = [
                ('admin', 15000, 5, 35, 20, 2, 120, '2024-12-15 10:30:00'),
                ('player1', 12000, 4, 28, 15, 3, 95, '2024-12-14 14:20:00'),
                ('player2', 9800, 3, 22, 12, 5, 110, '2024-12-13 09:15:00'),
                ('player3', 7500, 3, 18, 10, 7, 85, '2024-12-12 16:45:00'),
                ('player4', 5200, 2, 15, 8, 10, 70, '2024-12-11 11:30:00'),
            ]
            
            added = 0
            for score in sample_scores:
                try:
                    cursor.execute("""
                        INSERT INTO game_scores 
                        (name, score, level, coins, enemies, deaths, time, date)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """, score)
                    added += 1
                except Error as e:
                    if "Duplicate entry" not in str(e):
                        print(f"   Warning: Could not insert score for {score[0]}: {e}")
            
            connection.commit()
            print(f"✅ {added} sample game scores added!")
            
            # Verify tables were created
            print("\n🔍 Verifying table creation...")
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            print("📋 Database Tables:")
            for table in tables:
                print(f"   ✓ {table[0]}")
            
            # Display summary
            print("\n" + "="*60)
            print("✨ DATABASE INITIALIZATION COMPLETE! ✨")
            print("="*60)
            print("\n✅ Ready for Retro Platformer Game!")
            print("\n🚀 To start playing:")
            print("   1. Run: python app.py")
            print("   2. Login with: admin / admin123")
            print("   3. Play the game!")
            print("   4. Scores will save automatically to MySQL")
            print("\n" + "="*60)
            
            cursor.close()
            
    except Error as e:
        print(f"\n❌ Database Error: {e}")
        return False
        
    finally:
        if connection and connection.is_connected():
            connection.close()
            print("\n🔌 MySQL connection closed")
    
    return True


if __name__ == "__main__":
    print("="*60)
    print("🎮 RETRO PLATFORMER - DATABASE SETUP")
    print("="*60)
    print("\nThis script will:")
    print("  • Clean up old tables")
    print("  • Create fresh database structure")
    print("  • Create default admin account")
    print("  • Add sample game scores")
    print("\n⚠️  Make sure MySQL is running!")
    print("="*60)
    
    confirm = input("\nThis will CLEAR existing game data. Continue? (y/N): ")
    
    if confirm.lower() == 'y':
        if init_database():
            print("\n✅ SUCCESS! Your database is ready to use.")
        else:
            print("\n❌ FAILED! Please check the error messages above.")
    else:
        print("\n❌ Setup cancelled.")