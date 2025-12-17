"""
Insert game score into MySQL database using mysql.connector
Updated to use centralized config
"""
import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import DB_CONFIG, get_db_connection

def insert_game_score(game_data):
    """
    Insert a game score into the database
    
    Args:
        game_data: Dictionary with name, score, level, coins, enemies, deaths, time, date
    """
    connection = None
    try:
        connection = get_db_connection()
        
        if connection and connection.is_connected():
            cursor = connection.cursor()
            
            # Insert query
            insert_query = """
            INSERT INTO game_scores (name, score, level, coins, enemies, deaths, time, date)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            # Parse date string to datetime
            date_obj = datetime.strptime(game_data['date'], "%Y-%m-%d %H:%M")
            
            # Data tuple
            data = (
                game_data['name'],
                game_data['score'],
                game_data['level'],
                game_data['coins'],
                game_data['enemies'],
                game_data['deaths'],
                game_data['time'],
                date_obj
            )
            
            # Execute insert
            cursor.execute(insert_query, data)
            connection.commit()
            
            print(f"✅ Game score inserted successfully!")
            print(f"   Player: {game_data['name']}")
            print(f"   Score: {game_data['score']}")
            print(f"   Level: {game_data['level']}")
            print(f"   Record ID: {cursor.lastrowid}")
            
            cursor.close()
            return cursor.lastrowid
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return None
        
    finally:
        if connection and connection.is_connected():
            connection.close()
            print("🔌 MySQL connection closed")


def get_top_scores(limit=10):
    """Get top scores from database"""
    connection = None
    try:
        connection = get_db_connection()
        
        if connection and connection.is_connected():
            cursor = connection.cursor(dictionary=True)
            
            query = """
            SELECT name, score, level, coins, enemies, deaths, time, 
                   DATE_FORMAT(date, '%Y-%m-%d %H:%i') as date
            FROM game_scores
            ORDER BY score DESC
            LIMIT %s
            """
            
            cursor.execute(query, (limit,))
            results = cursor.fetchall()
            
            print(f"\n🏆 TOP {limit} SCORES:")
            print("-" * 80)
            for i, row in enumerate(results, 1):
                print(f"{i}. {row['name']} - Score: {row['score']} | Level: {row['level']} | "
                      f"Coins: {row['coins']} | Enemies: {row['enemies']} | "
                      f"Deaths: {row['deaths']} | Time: {row['time']}s | Date: {row['date']}")
            
            cursor.close()
            return results
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return []
        
    finally:
        if connection and connection.is_connected():
            connection.close()


# Example usage
if __name__ == "__main__":
    # Game data to insert
    game_data = {
        "name": "rev_244",
        "score": 11200,
        "level": 5,
        "coins": 32,
        "enemies": 15,
        "deaths": 1,
        "time": 73,
        "date": "2025-12-15 11:41"
    }
    
    # Insert the game score
    print("🎮 Inserting game score into database...")
    record_id = insert_game_score(game_data)
    
    if record_id:
        # Retrieve and display top scores
        print("\n" + "="*80)
        get_top_scores(limit=10)
