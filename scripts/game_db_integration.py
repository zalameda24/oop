"""
Integration script to save game scores from retro_platformer.py to MySQL
Updated to use centralized config
"""
import mysql.connector
from mysql.connector import Error
from datetime import datetime
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import DB_CONFIG, get_db_connection


class GameDatabase:
    """Handle game score database operations"""
    
    def __init__(self, db_config=None):
        """
        Initialize database connection
        
        Args:
            db_config: Dictionary with host, user, password, database (optional, uses default from config.py)
        """
        self.config = db_config or DB_CONFIG
    
    def save_game_score(self, username, score, level, coins, enemies, deaths, time_played):
        """
        Save a game score to the database
        
        Args:
            username: Player name
            score: Final score
            level: Level reached
            coins: Coins collected
            enemies: Enemies defeated
            deaths: Number of deaths
            time_played: Time played in seconds
        
        Returns:
            Record ID if successful, None otherwise
        """
        connection = None
        try:
            connection = get_db_connection()
            
            if connection and connection.is_connected():
                cursor = connection.cursor()
                
                insert_query = """
                INSERT INTO game_scores (name, score, level, coins, enemies, deaths, time, date)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                current_time = datetime.now()
                
                data = (
                    username,
                    score,
                    level,
                    coins,
                    enemies,
                    deaths,
                    time_played,
                    current_time
                )
                
                cursor.execute(insert_query, data)
                connection.commit()
                
                record_id = cursor.lastrowid
                print(f"💾 Game score saved! Record ID: {record_id}")
                
                cursor.close()
                return record_id
            else:
                print("❌ Failed to connect to database")
                return None
                
        except Error as e:
            print(f"❌ Database error: {e}")
            return None
            
        finally:
            if connection and connection.is_connected():
                connection.close()
    
    def get_leaderboard(self, limit=10):
        """
        Get top scores from database
        
        Args:
            limit: Number of top scores to retrieve
        
        Returns:
            List of score dictionaries
        """
        connection = None
        try:
            connection = get_db_connection()
            
            if connection and connection.is_connected():
                cursor = connection.cursor(dictionary=True)
                
                query = """
                SELECT id, name, score, level, coins, enemies, deaths, time,
                       DATE_FORMAT(date, '%Y-%m-%d %H:%i') as date
                FROM game_scores
                ORDER BY score DESC
                LIMIT %s
                """
                
                cursor.execute(query, (limit,))
                results = cursor.fetchall()
                
                cursor.close()
                return results
                
        except Error as e:
            print(f"❌ Database error: {e}")
            return []
            
        finally:
            if connection and connection.is_connected():
                connection.close()
    
    def get_player_scores(self, username, limit=10):
        """
        Get scores for a specific player
        
        Args:
            username: Player name
            limit: Number of scores to retrieve
        
        Returns:
            List of score dictionaries
        """
        connection = None
        try:
            connection = get_db_connection()
            
            if connection and connection.is_connected():
                cursor = connection.cursor(dictionary=True)
                
                query = """
                SELECT id, name, score, level, coins, enemies, deaths, time,
                       DATE_FORMAT(date, '%Y-%m-%d %H:%i') as date
                FROM game_scores
                WHERE name = %s
                ORDER BY score DESC
                LIMIT %s
                """
                
                cursor.execute(query, (username, limit))
                results = cursor.fetchall()
                
                cursor.close()
                return results
                
        except Error as e:
            print(f"❌ Database error: {e}")
            return []
            
        finally:
            if connection and connection.is_connected():
                connection.close()
    
    def get_player_best_score(self, username):
        """
        Get the best score for a player
        
        Args:
            username: Player name
        
        Returns:
            Best score record or None
        """
        scores = self.get_player_scores(username, limit=1)
        return scores[0] if scores else None


# Example usage with the retro platformer game
if __name__ == "__main__":
    # Initialize database handler (uses config.py settings)
    game_db = GameDatabase()
    
    # Example: Save a game score
    print("🎮 Saving game score...")
    game_db.save_game_score(
        username="rev_244",
        score=11200,
        level=5,
        coins=32,
        enemies=15,
        deaths=1,
        time_played=73
    )
    
    # Get leaderboard
    print("\n🏆 LEADERBOARD:")
    print("-" * 100)
    leaderboard = game_db.get_leaderboard(limit=10)
    for i, entry in enumerate(leaderboard, 1):
        print(f"{i}. {entry['name']:15} Score: {entry['score']:6} | Level: {entry['level']} | "
              f"Coins: {entry['coins']:3} | Enemies: {entry['enemies']:3} | "
              f"Deaths: {entry['deaths']} | Time: {entry['time']:3}s | {entry['date']}")
    
    # Get player's best score
    print(f"\n⭐ Best score for rev_244:")
    best = game_db.get_player_best_score("rev_244")
    if best:
        print(f"   Score: {best['score']} | Level: {best['level']} | Date: {best['date']}")
