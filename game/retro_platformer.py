"""
RETRO FC PLATFORMER - MySQL Integrated Version
Version: 4.0 - Database Integration
Removed JSON files, direct MySQL storage
"""

import tkinter as tk
from tkinter import messagebox, font as tkfont
import sys
import os
from datetime import datetime
from enum import Enum, auto
import random
import time

# Add parent directory to path for config import
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import get_db_connection


# ========== GAME STATES ==========
class GameState(Enum):
    MENU = auto()
    PLAYING = auto()
    PAUSED = auto()
    DYING = auto()
    GAME_OVER = auto()
    VICTORY = auto()


# ========== ANIMATION STATES ==========
class AnimState(Enum):
    IDLE = auto()
    RUNNING = auto()
    JUMPING = auto()
    FALLING = auto()
    DYING = auto()


class RetroGame:
    """Main game class with MySQL integration"""
    
    # ========== GAME CONSTANTS ==========
    WINDOW_WIDTH = 800
    WINDOW_HEIGHT = 600
    FPS = 60
    FRAME_DELAY = 1000 // FPS
    
    # Physics
    GRAVITY = 0.6
    JUMP_POWER = -12
    MOVE_SPEED = 4
    MAX_FALL_SPEED = 15
    
    # Player dimensions
    PLAYER_WIDTH = 28
    PLAYER_HEIGHT = 36
    
    # Enemy dimensions
    ENEMY_WIDTH = 26
    ENEMY_HEIGHT = 26
    ENEMY_SPEED = 1.5
    
    # Coin
    COIN_SIZE = 18
    
    # Colors
    COLOR_SKY = "#5C94FC"
    COLOR_SKY_GRADIENT = "#3C74DC"
    COLOR_GROUND = "#228B22"
    COLOR_GROUND_DARK = "#006400"
    COLOR_BRICK = "#CD853F"
    COLOR_BRICK_DARK = "#8B4513"
    COLOR_TEXT = "#FFFFFF"
    COLOR_UI_BG = "#1a1a2e"
    COLOR_UI_ACCENT = "#16213e"
    
    # Player colors
    COLOR_PLAYER_BODY = "#E52521"
    COLOR_PLAYER_BODY_DARK = "#8B0000"
    COLOR_PLAYER_FACE = "#FFDAB9"
    COLOR_PLAYER_HAIR = "#4A2C0A"
    COLOR_PLAYER_OVERALLS = "#0055A4"
    
    # Enemy colors
    COLOR_ENEMY_BODY = "#8B4513"
    COLOR_ENEMY_BODY_DARK = "#5D3A1A"
    COLOR_ENEMY_FEET = "#2F1810"
    
    # Coin colors
    COLOR_COIN = "#FFD700"
    COLOR_COIN_SHINE = "#FFFACD"
    COLOR_COIN_OUTLINE = "#FFA500"
    
    # Scoring
    POINTS_COIN = 100
    POINTS_ENEMY = 200
    POINTS_LEVEL = 1000
    
    # Death animation
    DEATH_ANIM_FRAMES = 60
    DEATH_JUMP_POWER = -10
    
    def __init__(self, root, user_data=None):
        """Initialize the game with MySQL integration"""
        self.root = root
        self.user_data = user_data or {"username": "Guest", "user_id": None}
        
        # Window setup
        username = self.user_data.get('username', 'Guest')
        self.root.title(f"🎮 RETRO FC PLATFORMER - Playing as {username}")
        self.root.resizable(False, False)
        self.root.configure(bg=self.COLOR_UI_BG)
        
        # Center window
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - self.WINDOW_WIDTH) // 2
        y = (screen_height - self.WINDOW_HEIGHT) // 2
        self.root.geometry(f"{self.WINDOW_WIDTH + 10}x{self.WINDOW_HEIGHT + 10}+{x}+{y}")
        
        # Create canvas
        self.canvas = tk.Canvas(
            root,
            width=self.WINDOW_WIDTH,
            height=self.WINDOW_HEIGHT,
            bg=self.COLOR_SKY,
            highlightthickness=0
        )
        self.canvas.pack(padx=5, pady=5)
        
        # Setup fonts
        self.setup_fonts()
        
        # Game state
        self.game_state = GameState.MENU
        
        # Player state
        self.player_x = 50
        self.player_y = 400
        self.player_vx = 0
        self.player_vy = 0
        self.player_facing_right = True
        self.player_on_ground = False
        self.player_lives = 3
        self.anim_state = AnimState.IDLE
        self.anim_frame = 0
        
        # Death animation
        self.death_anim_counter = 0
        self.death_y_start = 0
        
        # Game progress
        self.current_level = 1
        self.score = 0
        self.coins_collected = 0
        self.enemies_defeated = 0
        self.time_played = 0
        self.start_time = time.time()
        self.total_deaths = 0
        
        # Level objects
        self.platforms = []
        self.coins = []
        self.enemies = []
        self.goal = None
        self.decorations = []
        
        # Controls
        self.keys = {'left': False, 'right': False, 'jump': False}
        self.has_moved_this_level = False
        
        # Animation counters
        self.frame_count = 0
        self.coin_animation = 0
        self.flag_animation = 0
        
        # Leaderboard data
        self.leaderboard = []
        self.load_leaderboard_from_db()
        
        # UI buttons
        self.ui_buttons = []
        
        # Game loop control
        self.game_loop_id = None
        self.is_game_loop_running = False
        
        # Bind controls
        self.setup_controls()
        
        # Show main menu
        self.show_main_menu()
        
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_window_close)
    
    def setup_fonts(self):
        """Setup retro fonts"""
        try:
            self.font_title = tkfont.Font(family="Courier", size=28, weight="bold")
            self.font_large = tkfont.Font(family="Courier", size=20, weight="bold")
            self.font_medium = tkfont.Font(family="Courier", size=14, weight="bold")
            self.font_small = tkfont.Font(family="Courier", size=10, weight="bold")
        except:
            self.font_title = tkfont.Font(size=28, weight="bold")
            self.font_large = tkfont.Font(size=20, weight="bold")
            self.font_medium = tkfont.Font(size=14, weight="bold")
            self.font_small = tkfont.Font(size=10, weight="bold")
    
    # ========== DATABASE OPERATIONS ==========
    
    def load_leaderboard_from_db(self):
        """Load leaderboard from MySQL database"""
        try:
            conn = get_db_connection()
            if conn and conn.is_connected():
                cursor = conn.cursor(dictionary=True)
                
                cursor.execute("""
                    SELECT name, score, level, coins, enemies, deaths, time,
                           DATE_FORMAT(date, '%Y-%m-%d %H:%i') as date
                    FROM game_scores
                    ORDER BY score DESC
                    LIMIT 10
                """)
                
                self.leaderboard = cursor.fetchall()
                cursor.close()
                conn.close()
                print(f"✅ Loaded {len(self.leaderboard)} leaderboard entries from database")
        except Exception as e:
            print(f"❌ Failed to load leaderboard: {e}")
            self.leaderboard = []
    
    def save_score_to_db(self):
        """Save game score to MySQL database"""
        if self.score <= 0:
            return False
            
        try:
            conn = get_db_connection()
            if conn and conn.is_connected():
                cursor = conn.cursor()
                
                # Prepare data
                username = self.user_data.get('username', 'Guest')
                elapsed_time = int(time.time() - self.start_time)
                current_date = datetime.now()
                
                # Insert query
                insert_query = """
                INSERT INTO game_scores (name, score, level, coins, enemies, deaths, time, date)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                data = (
                    username,
                    self.score,
                    self.current_level,
                    self.coins_collected,
                    self.enemies_defeated,
                    self.total_deaths,
                    elapsed_time,
                    current_date
                )
                
                cursor.execute(insert_query, data)
                conn.commit()
                
                record_id = cursor.lastrowid
                print(f"✅ Score saved to database! Record ID: {record_id}")
                
                cursor.close()
                conn.close()
                
                # Reload leaderboard
                self.load_leaderboard_from_db()
                return True
        except Exception as e:
            print(f"❌ Failed to save score: {e}")
            return False
    
    def load_game_save_from_db(self):
        """Load game save from MySQL database"""
        try:
            conn = get_db_connection()
            if conn and conn.is_connected():
                cursor = conn.cursor(dictionary=True)
                
                username = self.user_data.get('username', 'Guest')
                
                cursor.execute("""
                    SELECT * FROM game_saves
                    WHERE username = %s
                    ORDER BY save_time DESC
                    LIMIT 1
                """, (username,))
                
                save_data = cursor.fetchone()
                
                if save_data:
                    self.current_level = save_data.get('level', 1)
                    self.score = save_data.get('score', 0)
                    self.coins_collected = save_data.get('coins_collected', 0)
                    self.enemies_defeated = save_data.get('enemies_defeated', 0)
                    self.player_lives = save_data.get('lives', 3)
                    self.total_deaths = save_data.get('total_deaths', 0)
                    self.time_played = save_data.get('time_played', 0)
                    
                    print(f"✅ Loaded save game for {username}: Level {self.current_level}, Score {self.score}")
                    cursor.close()
                    conn.close()
                    return True
                
                cursor.close()
                conn.close()
                return False
        except Exception as e:
            print(f"❌ Failed to load save: {e}")
            return False
    
    def save_game_to_db(self):
        """Save game progress to MySQL database"""
        if self.player_lives <= 0:
            return False
            
        try:
            conn = get_db_connection()
            if conn and conn.is_connected():
                cursor = conn.cursor()
                
                username = self.user_data.get('username', 'Guest')
                
                # Use INSERT ... ON DUPLICATE KEY UPDATE for upsert
                query = """
                INSERT INTO game_saves 
                (username, level, score, coins_collected, enemies_defeated, lives, total_deaths, time_played)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                level = VALUES(level),
                score = VALUES(score),
                coins_collected = VALUES(coins_collected),
                enemies_defeated = VALUES(enemies_defeated),
                lives = VALUES(lives),
                total_deaths = VALUES(total_deaths),
                time_played = VALUES(time_played),
                save_time = CURRENT_TIMESTAMP
                """
                
                data = (
                    username,
                    self.current_level,
                    self.score,
                    self.coins_collected,
                    self.enemies_defeated,
                    self.player_lives,
                    self.total_deaths,
                    int(self.time_played)
                )
                
                cursor.execute(query, data)
                conn.commit()
                
                print(f"✅ Game saved to database for {username}")
                
                cursor.close()
                conn.close()
                return True
        except Exception as e:
            print(f"❌ Failed to save game: {e}")
            return False
    
    def delete_game_save_from_db(self):
        """Delete game save from database"""
        try:
            conn = get_db_connection()
            if conn and conn.is_connected():
                cursor = conn.cursor()
                
                username = self.user_data.get('username', 'Guest')
                
                cursor.execute("DELETE FROM game_saves WHERE username = %s", (username,))
                conn.commit()
                
                print(f"✅ Deleted save game for {username}")
                
                cursor.close()
                conn.close()
                return True
        except Exception as e:
            print(f"❌ Failed to delete save: {e}")
            return False
    
    def check_save_exists(self):
        """Check if user has a saved game"""
        try:
            conn = get_db_connection()
            if conn and conn.is_connected():
                cursor = conn.cursor()
                
                username = self.user_data.get('username', 'Guest')
                
                cursor.execute("""
                    SELECT lives FROM game_saves 
                    WHERE username = %s
                """, (username,))
                
                result = cursor.fetchone()
                
                cursor.close()
                conn.close()
                
                if result and result[0] > 0:
                    return True
                return False
        except Exception as e:
            print(f"❌ Failed to check save: {e}")
            return False
    
    # ========== CONTROL SETUP ==========
    def setup_controls(self):
        self.root.bind('<KeyPress>', self.on_key_press)
        self.root.bind('<KeyRelease>', self.on_key_release)
    
    def on_key_press(self, event):
        key = event.keysym.lower()
        
        if self.game_state in [GameState.DYING, GameState.GAME_OVER, GameState.VICTORY]:
            return
        
        if self.game_state == GameState.MENU:
            if key in ['return', 'space']:
                self.start_new_game()
            return
        
        if self.game_state == GameState.PLAYING:
            if key in ['a', 'left']:
                self.keys['left'] = True
                self.player_facing_right = False
                self.has_moved_this_level = True
            elif key in ['d', 'right']:
                self.keys['right'] = True
                self.player_facing_right = True
                self.has_moved_this_level = True
            elif key in ['w', 'space', 'up']:
                self.keys['jump'] = True
                self.has_moved_this_level = True
            elif key == 'p':
                self.toggle_pause()
            elif key == 'escape':
                self.show_pause_menu()
        
        elif self.game_state == GameState.PAUSED:
            if key in ['p', 'escape']:
                self.toggle_pause()
    
    def on_key_release(self, event):
        key = event.keysym.lower()
        if key in ['a', 'left']:
            self.keys['left'] = False
        elif key in ['d', 'right']:
            self.keys['right'] = False
        elif key in ['w', 'space', 'up']:
            self.keys['jump'] = False
    
    def toggle_pause(self):
        if self.game_state == GameState.PLAYING:
            self.game_state = GameState.PAUSED
            self.save_game_to_db()
            self.stop_game_loop()
        elif self.game_state == GameState.PAUSED:
            self.game_state = GameState.PLAYING
            self.start_game_loop()
    
    # ========== GAME LOOP CONTROL ==========
    def start_game_loop(self):
        """Start the game loop"""
        if not self.is_game_loop_running:
            self.is_game_loop_running = True
            self.game_loop()
    
    def stop_game_loop(self):
        """Stop the game loop"""
        self.is_game_loop_running = False
        if self.game_loop_id:
            self.root.after_cancel(self.game_loop_id)
            self.game_loop_id = None
    
    # ========== MAIN MENU ==========
    def show_main_menu(self):
        """Show main menu"""
        self.stop_game_loop()
        
        self.game_state = GameState.MENU
        self.clear_ui_buttons()
        self.canvas.delete('all')
        
        # Background
        self.draw_menu_background()
        
        # Title
        self.canvas.create_text(self.WINDOW_WIDTH // 2 + 3, 103, text="RETRO FC",
                               fill="#000000", font=self.font_title)
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 100, text="RETRO FC",
                               fill="#FFD700", font=self.font_title)
        
        self.canvas.create_text(self.WINDOW_WIDTH // 2 + 2, 142, text="PLATFORMER",
                               fill="#000000", font=self.font_large)
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 140, text="PLATFORMER",
                               fill="#FFFFFF", font=self.font_large)
        
        # Display current user
        username = self.user_data.get('username', 'Guest')
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 180,
                               text=f"Player: {username}",
                               fill="#00FF00", font=self.font_medium)
        
        # Draw player sprite
        self.draw_player_sprite(self.WINDOW_WIDTH // 2 - 14, 210, AnimState.IDLE, True)
        
        # Menu buttons
        btn_y = 300
        
        # New Game button
        new_game_btn = tk.Button(
            self.root, text="🎮 NEW GAME", command=self.start_new_game,
            font=self.font_medium, bg='#228B22', fg='white',
            activebackground='#32CD32', activeforeground='white',
            width=18, pady=8, relief='raised', bd=3
        )
        self.canvas.create_window(self.WINDOW_WIDTH // 2, btn_y, window=new_game_btn)
        self.ui_buttons.append(new_game_btn)
        
        # Continue button (if save exists with lives)
        if self.check_save_exists():
            continue_btn = tk.Button(
                self.root, text="▶ CONTINUE", command=self.continue_game,
                font=self.font_medium, bg='#0055A4', fg='white',
                activebackground='#0077CC', activeforeground='white',
                width=18, pady=8, relief='raised', bd=3
            )
            self.canvas.create_window(self.WINDOW_WIDTH // 2, btn_y + 60, window=continue_btn)
            self.ui_buttons.append(continue_btn)
            btn_y += 60
        
        # Leaderboard button
        lb_btn = tk.Button(
            self.root, text="🏆 LEADERBOARD", command=self.show_leaderboard_screen,
            font=self.font_medium, bg='#DAA520', fg='white',
            activebackground='#FFD700', activeforeground='black',
            width=18, pady=8, relief='raised', bd=3
        )
        self.canvas.create_window(self.WINDOW_WIDTH // 2, btn_y + 60, window=lb_btn)
        self.ui_buttons.append(lb_btn)
        
        # Change Account button
        change_btn = tk.Button(
            self.root, text="🔄 CHANGE ACCOUNT", command=self.change_account,
            font=self.font_medium, bg='#8B4513', fg='white',
            activebackground='#A0522D', activeforeground='white',
            width=18, pady=8, relief='raised', bd=3
        )
        self.canvas.create_window(self.WINDOW_WIDTH // 2, btn_y + 120, window=change_btn)
        self.ui_buttons.append(change_btn)
        
        # Quit button
        quit_btn = tk.Button(
            self.root, text="✖ QUIT", command=self.quit_game,
            font=self.font_medium, bg='#8B0000', fg='white',
            activebackground='#CD5C5C', activeforeground='white',
            width=18, pady=8, relief='raised', bd=3
        )
        self.canvas.create_window(self.WINDOW_WIDTH // 2, btn_y + 180, window=quit_btn)
        self.ui_buttons.append(quit_btn)
        
        # Controls hint
        self.canvas.create_text(self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT - 60,
                               text="CONTROLS: A/← LEFT | D/→ RIGHT | W/SPACE JUMP",
                               fill='#FFFFFF', font=self.font_small)
        self.canvas.create_text(self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT - 40,
                               text="P = PAUSE | ESC = MENU", fill='#AAAAAA', font=self.font_small)
        
        # Version info
        self.canvas.create_text(self.WINDOW_WIDTH - 60, self.WINDOW_HEIGHT - 15,
                               text="v4.0 MySQL", fill='#666666', font=self.font_small)
    
    def draw_menu_background(self):
        """Draw menu background"""
        for i in range(10):
            shade = self.COLOR_SKY if i < 5 else self.COLOR_SKY_GRADIENT
            self.canvas.create_rectangle(0, i * 60, self.WINDOW_WIDTH, (i + 1) * 60,
                                       fill=shade, outline='')
        
        cloud_positions = [(100, 80), (350, 50), (600, 90), (750, 60)]
        for cx, cy in cloud_positions:
            self.draw_cloud(cx, cy)
        
        self.canvas.create_rectangle(0, 520, self.WINDOW_WIDTH, self.WINDOW_HEIGHT,
                                   fill=self.COLOR_GROUND, outline='')
        self.canvas.create_rectangle(0, 530, self.WINDOW_WIDTH, self.WINDOW_HEIGHT,
                                   fill=self.COLOR_GROUND_DARK, outline='')
        
        self.draw_hill(150, 520, 100)
        self.draw_hill(450, 520, 80)
        self.draw_hill(650, 520, 120)
    
    def draw_cloud(self, x, y):
        cloud_color = "#FFFFFF"
        self.canvas.create_oval(x - 30, y - 15, x + 30, y + 15, fill=cloud_color, outline='')
        self.canvas.create_oval(x - 50, y - 5, x - 10, y + 20, fill=cloud_color, outline='')
        self.canvas.create_oval(x + 10, y - 5, x + 50, y + 20, fill=cloud_color, outline='')
    
    def draw_hill(self, x, y, size):
        points = [x - size, y, x, y - size * 0.6, x + size, y]
        self.canvas.create_polygon(points, fill='#006400', outline='')
    
    def change_account(self):
        """Change account - goes back to login"""
        self.save_game_to_db()
        self.stop_game_loop()
        self.root.destroy()
    
    # ========== GAME MANAGEMENT ==========
    def start_new_game(self):
        """Start a new game"""
        self.clear_ui_buttons()
        self.stop_game_loop()
        
        # Reset all game state
        self.player_lives = 3
        self.score = 0
        self.coins_collected = 0
        self.enemies_defeated = 0
        self.current_level = 1
        self.time_played = 0
        self.start_time = time.time()
        self.total_deaths = 0
        
        # Delete old save from database
        self.delete_game_save_from_db()
        
        # Load first level and start
        self.load_level(1)
        self.game_state = GameState.PLAYING
        print(f"🆕 New game started for {self.user_data.get('username')}! Lives: {self.player_lives}")
        self.start_game_loop()
    
    def continue_game(self):
        """Continue from saved game"""
        self.clear_ui_buttons()
        self.stop_game_loop()
        
        if not self.load_game_save_from_db():
            messagebox.showwarning("No Save Found", "No saved game found. Starting new game.")
            self.start_new_game()
            return
        
        if self.player_lives <= 0:
            messagebox.showwarning("Cannot Continue", "No lives remaining! Please start a new game.")
            self.show_main_menu()
            return
            
        self.load_level(self.current_level)
        self.game_state = GameState.PLAYING
        print(f"▶ Continue game for {self.user_data.get('username')}! Lives: {self.player_lives}")
        self.start_game_loop()
    
    def clear_ui_buttons(self):
        """Clear UI buttons"""
        for btn in self.ui_buttons:
            try:
                btn.destroy()
            except:
                pass
        self.ui_buttons = []
    
    # ========== LEVEL MANAGEMENT ==========
    def load_level(self, level_num):
        """Load a level"""
        self.current_level = level_num
        self.platforms = []
        self.coins = []
        self.enemies = []
        self.decorations = []
        self.goal = None
        
        # Reset player
        self.player_x = 50
        self.player_y = 400
        self.player_vx = 0
        self.player_vy = 0
        self.player_on_ground = False
        self.player_facing_right = True
        self.anim_state = AnimState.IDLE
        self.anim_frame = 0
        self.has_moved_this_level = False
        self.keys = {'left': False, 'right': False, 'jump': False}
        
        # Create level
        level_creators = {
            1: self.create_level_1,
            2: self.create_level_2,
            3: self.create_level_3,
            4: self.create_level_4,
            5: self.create_level_5
        }
        
        if level_num in level_creators:
            level_creators[level_num]()
        else:
            self.show_victory()
    
    def create_level_1(self):
        self.platforms.append({'x': 0, 'y': 550, 'w': 800, 'h': 50, 'type': 'ground'})
        self.platforms.append({'x': 200, 'y': 450, 'w': 100, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 350, 'y': 380, 'w': 100, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 500, 'y': 310, 'w': 100, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 650, 'y': 240, 'w': 100, 'h': 20, 'type': 'brick'})
        
        self.coins.append({'x': 250, 'y': 410, 'collected': False})
        self.coins.append({'x': 400, 'y': 340, 'collected': False})
        self.coins.append({'x': 550, 'y': 270, 'collected': False})
        self.coins.append({'x': 700, 'y': 200, 'collected': False})
        
        self.enemies.append({
            'x': 400, 'y': 526, 'vx': 1,
            'patrol_min': 300, 'patrol_max': 500, 'alive': True
        })
        
        self.goal = {'x': 700, 'y': 190, 'w': 30, 'h': 50}
        
        self.decorations = [
            {'type': 'cloud', 'x': 150, 'y': 80},
            {'type': 'cloud', 'x': 450, 'y': 60},
            {'type': 'cloud', 'x': 700, 'y': 90},
            {'type': 'bush', 'x': 100, 'y': 550},
            {'type': 'bush', 'x': 600, 'y': 550}
        ]
    
    def create_level_2(self):
        self.platforms.append({'x': 0, 'y': 550, 'w': 800, 'h': 50, 'type': 'ground'})
        
        self.platforms.append({'x': 100, 'y': 480, 'w': 80, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 220, 'y': 410, 'w': 80, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 340, 'y': 340, 'w': 80, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 460, 'y': 270, 'w': 80, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 580, 'y': 200, 'w': 80, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 680, 'y': 280, 'w': 100, 'h': 20, 'type': 'brick'})
        
        self.coins.append({'x': 140, 'y': 440, 'collected': False})
        self.coins.append({'x': 260, 'y': 370, 'collected': False})
        self.coins.append({'x': 380, 'y': 300, 'collected': False})
        self.coins.append({'x': 500, 'y': 230, 'collected': False})
        self.coins.append({'x': 620, 'y': 160, 'collected': False})
        self.coins.append({'x': 730, 'y': 240, 'collected': False})
        
        self.enemies.append({
            'x': 260, 'y': 386, 'vx': 1,
            'patrol_min': 220, 'patrol_max': 300, 'alive': True
        })
        self.enemies.append({
            'x': 500, 'y': 246, 'vx': 1,
            'patrol_min': 460, 'patrol_max': 540, 'alive': True
        })
        
        self.goal = {'x': 730, 'y': 230, 'w': 30, 'h': 50}
        
        self.decorations = [
            {'type': 'cloud', 'x': 100, 'y': 70},
            {'type': 'cloud', 'x': 400, 'y': 50},
            {'type': 'cloud', 'x': 650, 'y': 80}
        ]
    
    def create_level_3(self):
        self.platforms.append({'x': 0, 'y': 550, 'w': 800, 'h': 50, 'type': 'ground'})
        
        self.platforms.append({'x': 150, 'y': 470, 'w': 120, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 320, 'y': 410, 'w': 120, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 490, 'y': 350, 'w': 120, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 320, 'y': 290, 'w': 120, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 150, 'y': 230, 'w': 120, 'h': 20, 'type': 'brick'})
        self.platforms.append({'x': 550, 'y': 190, 'w': 200, 'h': 20, 'type': 'brick'})
        
        self.coins.append({'x': 210, 'y': 430, 'collected': False})
        self.coins.append({'x': 380, 'y': 370, 'collected': False})
        self.coins.append({'x': 550, 'y': 310, 'collected': False})
        self.coins.append({'x': 380, 'y': 250, 'collected': False})
        self.coins.append({'x': 210, 'y': 190, 'collected': False})
        self.coins.append({'x': 650, 'y': 150, 'collected': False})
        
        self.enemies.append({
            'x': 210, 'y': 446, 'vx': 1.2,
            'patrol_min': 150, 'patrol_max': 270, 'alive': True
        })
        self.enemies.append({
            'x': 380, 'y': 386, 'vx': 1.2,
            'patrol_min': 320, 'patrol_max': 440, 'alive': True
        })
        self.enemies.append({
            'x': 550, 'y': 326, 'vx': 1.2,
            'patrol_min': 490, 'patrol_max': 610, 'alive': True
        })
        self.enemies.append({
            'x': 650, 'y': 166, 'vx': 1.5,
            'patrol_min': 550, 'patrol_max': 750, 'alive': True
        })
        
        self.goal = {'x': 720, 'y': 140, 'w': 30, 'h': 50}
    
    def create_level_4(self):
        self.platforms.append({'x': 0, 'y': 550, 'w': 800, 'h': 50, 'type': 'ground'})
        
        narrow_plats = [
            {'x': 100, 'y': 480, 'w': 70, 'h': 20},
            {'x': 200, 'y': 420, 'w': 70, 'h': 20},
            {'x': 300, 'y': 360, 'w': 70, 'h': 20},
            {'x': 400, 'y': 300, 'w': 70, 'h': 20},
            {'x': 500, 'y': 240, 'w': 70, 'h': 20},
            {'x': 600, 'y': 180, 'w': 70, 'h': 20},
            {'x': 680, 'y': 250, 'w': 100, 'h': 20}
        ]
        for plat in narrow_plats:
            plat['type'] = 'brick'
            self.platforms.append(plat)
        
        for plat in narrow_plats:
            self.coins.append({
                'x': plat['x'] + plat['w'] // 2,
                'y': plat['y'] - 40,
                'collected': False
            })
        
        self.enemies.append({
            'x': 235, 'y': 396, 'vx': 1,
            'patrol_min': 200, 'patrol_max': 270, 'alive': True
        })
        self.enemies.append({
            'x': 435, 'y': 276, 'vx': 1,
            'patrol_min': 400, 'patrol_max': 470, 'alive': True
        })
        self.enemies.append({
            'x': 730, 'y': 226, 'vx': 1.5,
            'patrol_min': 680, 'patrol_max': 780, 'alive': True
        })
        
        self.goal = {'x': 730, 'y': 200, 'w': 30, 'h': 50}
    
    def create_level_5(self):
        self.platforms.append({'x': 0, 'y': 550, 'w': 800, 'h': 50, 'type': 'ground'})
        
        level_plats = [
            {'x': 80, 'y': 490, 'w': 90, 'h': 20},
            {'x': 200, 'y': 440, 'w': 70, 'h': 20},
            {'x': 300, 'y': 390, 'w': 70, 'h': 20},
            {'x': 400, 'y': 330, 'w': 90, 'h': 20},
            {'x': 520, 'y': 270, 'w': 70, 'h': 20},
            {'x': 620, 'y': 210, 'w': 70, 'h': 20},
            {'x': 500, 'y': 150, 'w': 90, 'h': 20},
            {'x': 650, 'y': 100, 'w': 130, 'h': 20}
        ]
        for plat in level_plats:
            plat['type'] = 'brick'
            self.platforms.append(plat)
        
        coin_positions = [
            (125, 450), (235, 400), (335, 350), (445, 290),
            (555, 230), (655, 170), (545, 110), (715, 60)
        ]
        for x, y in coin_positions:
            self.coins.append({'x': x, 'y': y, 'collected': False})
        
        self.enemies.append({
            'x': 125, 'y': 466, 'vx': 1,
            'patrol_min': 80, 'patrol_max': 170, 'alive': True
        })
        self.enemies.append({
            'x': 235, 'y': 416, 'vx': 1,
            'patrol_min': 200, 'patrol_max': 270, 'alive': True
        })
        self.enemies.append({
            'x': 445, 'y': 306, 'vx': 1.2,
            'patrol_min': 400, 'patrol_max': 490, 'alive': True
        })
        self.enemies.append({
            'x': 555, 'y': 246, 'vx': 1.2,
            'patrol_min': 520, 'patrol_max': 590, 'alive': True
        })
        self.enemies.append({
            'x': 715, 'y': 76, 'vx': 1.5,
            'patrol_min': 650, 'patrol_max': 780, 'alive': True
        })
        
        self.goal = {'x': 750, 'y': 50, 'w': 30, 'h': 50}
    
    # ========== GAME PHYSICS ==========
    def update_physics(self):
        """Update physics"""
        if self.keys['left']:
            self.player_vx = -self.MOVE_SPEED
        elif self.keys['right']:
            self.player_vx = self.MOVE_SPEED
        else:
            self.player_vx = 0
        
        self.player_vy += self.GRAVITY
        if self.player_vy > self.MAX_FALL_SPEED:
            self.player_vy = self.MAX_FALL_SPEED
        
        if self.keys['jump'] and self.player_on_ground:
            self.player_vy = self.JUMP_POWER
            self.player_on_ground = False
        
        new_x = self.player_x + self.player_vx
        new_y = self.player_y + self.player_vy
        
        # Horizontal collision
        if not self.check_platform_collision(new_x, self.player_y, self.PLAYER_WIDTH, self.PLAYER_HEIGHT):
            if 0 <= new_x <= self.WINDOW_WIDTH - self.PLAYER_WIDTH:
                self.player_x = new_x
        
        # Vertical collision
        self.player_on_ground = False
        platform = self.check_platform_collision(
            self.player_x, new_y, self.PLAYER_WIDTH, self.PLAYER_HEIGHT
        )
        
        if platform:
            if self.player_vy > 0:  # Falling
                self.player_y = platform['y'] - self.PLAYER_HEIGHT
                self.player_vy = 0
                self.player_on_ground = True
            elif self.player_vy < 0:  # Jumping up
                self.player_y = platform['y'] + platform['h']
                self.player_vy = 0
        else:
            self.player_y = new_y
        
        # Update animation
        if not self.player_on_ground:
            if self.player_vy < 0:
                self.anim_state = AnimState.JUMPING
            else:
                self.anim_state = AnimState.FALLING
        elif abs(self.player_vx) > 0:
            self.anim_state = AnimState.RUNNING
        else:
            self.anim_state = AnimState.IDLE
        
        self.anim_frame = (self.anim_frame + 1) % 30
        
        # Check death by falling
        if self.player_y > self.WINDOW_HEIGHT:
            self.start_death()
    
    def check_platform_collision(self, x, y, w, h):
        """Check platform collision"""
        for platform in self.platforms:
            if (x + w > platform['x'] and
                x < platform['x'] + platform['w'] and
                y + h > platform['y'] and
                y < platform['y'] + platform['h']):
                return platform
        return None
    
    def check_collision(self, x1, y1, w1, h1, x2, y2, w2, h2):
        """Check rectangle collision"""
        return (x1 + w1 > x2 and x1 < x2 + w2 and
                y1 + h1 > y2 and y1 < y2 + h2)
    
    # ========== ENEMY AND COIN LOGIC ==========
    def update_enemies(self):
        """Update enemies"""
        for enemy in self.enemies:
            if not enemy['alive']:
                continue
            
            enemy['x'] += enemy['vx']
            
            if enemy['x'] <= enemy['patrol_min'] or enemy['x'] >= enemy['patrol_max']:
                enemy['vx'] = -enemy['vx']
            
            if self.check_collision(
                self.player_x, self.player_y, self.PLAYER_WIDTH, self.PLAYER_HEIGHT,
                enemy['x'], enemy['y'], self.ENEMY_WIDTH, self.ENEMY_HEIGHT
            ):
                if self.player_vy > 0 and self.player_y + self.PLAYER_HEIGHT - 10 < enemy['y'] + 5:
                    enemy['alive'] = False
                    self.score += self.POINTS_ENEMY
                    self.enemies_defeated += 1
                    self.player_vy = -8
                else:
                    self.start_death()
    
    def update_coins(self):
        """Update coins"""
        for coin in self.coins:
            if coin['collected']:
                continue
            
            if self.check_collision(
                self.player_x, self.player_y, self.PLAYER_WIDTH, self.PLAYER_HEIGHT,
                coin['x'] - self.COIN_SIZE // 2, coin['y'] - self.COIN_SIZE // 2,
                self.COIN_SIZE, self.COIN_SIZE
            ):
                coin['collected'] = True
                self.coins_collected += 1
                self.score += self.POINTS_COIN
    
    def check_goal(self):
        """Check goal"""
        if not self.goal:
            return
        
        # Simple collision check
        player_center_x = self.player_x + self.PLAYER_WIDTH // 2
        player_center_y = self.player_y + self.PLAYER_HEIGHT // 2
        goal_center_x = self.goal['x'] + self.goal['w'] // 2
        goal_center_y = self.goal['y'] + self.goal['h'] // 2
        
        dist_x = abs(player_center_x - goal_center_x)
        dist_y = abs(player_center_y - goal_center_y)
        
        if dist_x < 10 and dist_y < 10:
            print(f"🎉 GOAL REACHED! Level {self.current_level} completed!")
            self.complete_level()
    
    # ========== DEATH SYSTEM ==========
    def start_death(self):
        """Start death - FIXED VERSION"""
        if self.game_state == GameState.DYING:
            return
        
        print(f"💀 Player died! Current lives: {self.player_lives}")
        self.total_deaths += 1
        print(f"📊 Total deaths: {self.total_deaths}")
        
        self.game_state = GameState.DYING
        self.anim_state = AnimState.DYING
        self.death_anim_counter = 0
        self.death_y_start = self.player_y
        self.player_vy = self.DEATH_JUMP_POWER
        self.player_vx = 0
        self.keys = {'left': False, 'right': False, 'jump': False}
    
    def update_death_animation(self):
        """Update death animation"""
        self.death_anim_counter += 1
        self.player_vy += self.GRAVITY * 0.8
        self.player_y += self.player_vy
        
        if self.death_anim_counter >= self.DEATH_ANIM_FRAMES or self.player_y > self.WINDOW_HEIGHT + 50:
            self.complete_death()
    
    def complete_death(self):
        """Complete death - FIXED GAME OVER LOGIC"""
        print(f"💀 Death animation complete! Lives before: {self.player_lives}")
        
        # DECREASE LIVES
        self.player_lives -= 1
        print(f"💔 Lives after death: {self.player_lives}")
        
        # CHECK FOR GAME OVER - 3 DEATHS = GAME OVER
        if self.player_lives <= 0:
            print("🔥 GAME OVER! No lives remaining!")
            print(f"📊 Total deaths in this game: {self.total_deaths}")
            
            # Set game state to GAME_OVER
            self.game_state = GameState.GAME_OVER
            
            # Save final score to database
            self.save_score_to_db()
            
            # Show game over screen immediately
            self.root.after(100, self.show_game_over_screen)
        else:
            print(f"🔄 Respawn with {self.player_lives} lives remaining")
            # Respawn player
            self.respawn_player()
    
    def show_game_over_screen(self):
        """Show game over screen - IMPROVED VERSION"""
        print("🎮 Showing GAME OVER screen")
        
        # Stop game loop
        self.stop_game_loop()
        self.game_state = GameState.GAME_OVER
        self.clear_ui_buttons()
        self.canvas.delete('all')
        
        # Game over background
        self.canvas.create_rectangle(0, 0, self.WINDOW_WIDTH, self.WINDOW_HEIGHT,
                                   fill='#000000', outline='')
        
        # Game over text
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 150,
                               text="GAME OVER",
                               fill='#FF0000', font=self.font_title)
        
        # Skull emoji
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 220,
                               text="💀",
                               fill='#FFFFFF', font=tkfont.Font(size=100))
        
        # Final stats
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 300,
                               text=f"Final Score: {self.score}",
                               fill='#FFFFFF', font=self.font_large)
        
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 330,
                               text=f"Level Reached: {self.current_level}",
                               fill='#AAAAAA', font=self.font_medium)
        
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 360,
                               text=f"Total Deaths: {self.total_deaths}",
                               fill='#AAAAAA', font=self.font_medium)
        
        # Game over message
        username = self.user_data.get('username', 'Player')
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 400,
                               text=f"Better luck next time, {username}!",
                               fill='#FF6B6B', font=self.font_medium)
        
        # Buttons
        btn_y = 480
        
        restart_btn = tk.Button(
            self.root, text="🔄 PLAY AGAIN", command=self.start_new_game,
            font=self.font_medium, bg='#228B22', fg='white',
            width=15, pady=8
        )
        self.canvas.create_window(self.WINDOW_WIDTH // 2 - 100, btn_y, window=restart_btn)
        self.ui_buttons.append(restart_btn)
        
        menu_btn = tk.Button(
            self.root, text="📋 MAIN MENU", command=self.show_main_menu,
            font=self.font_medium, bg='#0055A4', fg='white',
            width=15, pady=8
        )
        self.canvas.create_window(self.WINDOW_WIDTH // 2 + 100, btn_y, window=menu_btn)
        self.ui_buttons.append(menu_btn)
        
        # Leaderboard button
        lb_btn = tk.Button(
            self.root, text="🏆 VIEW LEADERBOARD", command=self.show_leaderboard_screen,
            font=self.font_medium, bg='#DAA520', fg='white',
            width=20, pady=8
        )
        self.canvas.create_window(self.WINDOW_WIDTH // 2, btn_y + 70, window=lb_btn)
        self.ui_buttons.append(lb_btn)
        
        # Force update
        self.canvas.update()
        print("✅ Game over screen displayed!")
    
    def respawn_player(self):
        """Respawn player after death"""
        print(f"🔄 Respawning player at Level {self.current_level}")
        
        # Reset position
        self.player_x = 50
        self.player_y = 400
        self.player_vx = 0
        self.player_vy = 0
        
        # Reset animation
        self.anim_state = AnimState.IDLE
        self.anim_frame = 0
        self.player_on_ground = False
        self.player_facing_right = True
        
        # Reset controls
        self.keys = {'left': False, 'right': False, 'jump': False}
        self.has_moved_this_level = False
        
        # Reset enemies for current level
        for enemy in self.enemies:
            enemy['alive'] = True
        
        # Reset coins for current level
        for coin in self.coins:
            coin['collected'] = False
        
        # Resume playing
        self.game_state = GameState.PLAYING
    
    # ========== LEVEL COMPLETION ==========
    def complete_level(self):
        """Complete level"""
        print(f"🏁 Level {self.current_level} complete!")
        
        self.score += self.POINTS_LEVEL
        self.save_game_to_db()
        
        if self.current_level >= 5:
            print("🎊 VICTORY! All levels completed!")
            self.game_state = GameState.VICTORY
            self.stop_game_loop()
            self.save_score_to_db()
            self.root.after(100, self.show_victory)
        else:
            next_level = self.current_level + 1
            print(f"📈 Loading next level: {next_level}")
            self.load_level(next_level)
            self.game_state = GameState.PLAYING
    
    # ========== RENDERING ==========
    def render(self):
        """Render game"""
        self.canvas.delete('all')
        
        # Background
        for i in range(6):
            color = self.COLOR_SKY if i < 3 else self.COLOR_SKY_GRADIENT
            self.canvas.create_rectangle(0, i * 100, self.WINDOW_WIDTH, (i + 1) * 100,
                                       fill=color, outline='')
        
        # Decorations
        for deco in self.decorations:
            if deco['type'] == 'cloud':
                self.draw_cloud(deco['x'], deco['y'])
            elif deco['type'] == 'bush':
                self.draw_bush(deco['x'], deco['y'])
        
        # Platforms
        for platform in self.platforms:
            self.draw_platform(platform)
        
        # Coins
        self.coin_animation = (self.coin_animation + 1) % 30
        for coin in self.coins:
            if not coin['collected']:
                self.draw_coin(coin)
        
        # Enemies
        for enemy in self.enemies:
            if enemy['alive']:
                self.draw_enemy(enemy)
        
        # Goal flag
        if self.goal:
            self.draw_goal_flag()
        
        # Player
        self.draw_player()
        
        # UI
        self.render_ui()
        
        # Pause overlay
        if self.game_state == GameState.PAUSED:
            self.canvas.create_rectangle(0, 0, self.WINDOW_WIDTH, self.WINDOW_HEIGHT,
                                       fill='#000000', stipple='gray50')
            self.canvas.create_text(self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT // 2 - 20,
                                  text="⏸ PAUSED", fill='#FFFFFF', font=self.font_large)
            self.canvas.create_text(self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT // 2 + 20,
                                  text="Press P to Resume", fill='#AAAAAA', font=self.font_medium)
    
    def draw_platform(self, platform):
        if platform['type'] == 'ground':
            self.canvas.create_rectangle(
                platform['x'], platform['y'],
                platform['x'] + platform['w'], platform['y'] + platform['h'],
                fill=self.COLOR_GROUND_DARK, outline=''
            )
            self.canvas.create_rectangle(
                platform['x'], platform['y'],
                platform['x'] + platform['w'], platform['y'] + 10,
                fill=self.COLOR_GROUND, outline=''
            )
        else:
            self.canvas.create_rectangle(
                platform['x'], platform['y'],
                platform['x'] + platform['w'], platform['y'] + platform['h'],
                fill=self.COLOR_BRICK, outline=''
            )
            self.canvas.create_rectangle(
                platform['x'], platform['y'],
                platform['x'] + platform['w'], platform['y'] + 4,
                fill='#DEB887', outline=''
            )
            self.canvas.create_rectangle(
                platform['x'], platform['y'] + platform['h'] - 4,
                platform['x'] + platform['w'], platform['y'] + platform['h'],
                fill=self.COLOR_BRICK_DARK, outline=''
            )
            for i in range(0, platform['w'], 25):
                self.canvas.create_line(
                    platform['x'] + i, platform['y'],
                    platform['x'] + i, platform['y'] + platform['h'],
                    fill=self.COLOR_BRICK_DARK, width=1
                )
    
    def draw_coin(self, coin):
        offset = -3 if self.coin_animation < 15 else 3
        
        self.canvas.create_oval(
            coin['x'] - self.COIN_SIZE // 2 + 2,
            coin['y'] - self.COIN_SIZE // 2 + offset + 2,
            coin['x'] + self.COIN_SIZE // 2 + 2,
            coin['y'] + self.COIN_SIZE // 2 + offset + 2,
            fill='#000000', outline='', stipple='gray50'
        )
        
        self.canvas.create_oval(
            coin['x'] - self.COIN_SIZE // 2,
            coin['y'] - self.COIN_SIZE // 2 + offset,
            coin['x'] + self.COIN_SIZE // 2,
            coin['y'] + self.COIN_SIZE // 2 + offset,
            fill=self.COLOR_COIN, outline=self.COLOR_COIN_OUTLINE, width=2
        )
        
        self.canvas.create_oval(
            coin['x'] - 5, coin['y'] - 5 + offset,
            coin['x'] - 1, coin['y'] - 1 + offset,
            fill=self.COLOR_COIN_SHINE, outline=''
        )
    
    def draw_enemy(self, enemy):
        ex, ey = enemy['x'], enemy['y']
        
        self.canvas.create_oval(
            ex, ey + 4,
            ex + self.ENEMY_WIDTH, ey + self.ENEMY_HEIGHT,
            fill=self.COLOR_ENEMY_BODY, outline=self.COLOR_ENEMY_BODY_DARK, width=2
        )
        
        self.canvas.create_arc(
            ex - 2, ey - 4,
            ex + self.ENEMY_WIDTH + 2, ey + 16,
            start=0, extent=180,
            fill=self.COLOR_ENEMY_BODY_DARK, outline=''
        )
        
        foot_offset = 2 if (self.frame_count // 10) % 2 == 0 else 0
        self.canvas.create_oval(
            ex + 2, ey + self.ENEMY_HEIGHT - 6 + foot_offset,
            ex + 10, ey + self.ENEMY_HEIGHT + 2,
            fill=self.COLOR_ENEMY_FEET, outline=''
        )
        self.canvas.create_oval(
            ex + self.ENEMY_WIDTH - 10, ey + self.ENEMY_HEIGHT - 6 - foot_offset,
            ex + self.ENEMY_WIDTH - 2, ey + self.ENEMY_HEIGHT + 2,
            fill=self.COLOR_ENEMY_FEET, outline=''
        )
        
        eye_offset = 3 if enemy['vx'] > 0 else -3
        self.canvas.create_oval(
            ex + 5 + eye_offset, ey + 8,
            ex + 12 + eye_offset, ey + 16,
            fill='#FFFFFF', outline='#000000'
        )
        self.canvas.create_oval(
            ex + 14 + eye_offset, ey + 8,
            ex + 21 + eye_offset, ey + 16,
            fill='#FFFFFF', outline='#000000'
        )
        
        self.canvas.create_oval(
            ex + 7 + eye_offset, ey + 10,
            ex + 10 + eye_offset, ey + 14,
            fill='#000000', outline=''
        )
        self.canvas.create_oval(
            ex + 16 + eye_offset, ey + 10,
            ex + 19 + eye_offset, ey + 14,
            fill='#000000', outline=''
        )
        
        self.canvas.create_line(
            ex + 4, ey + 8, ex + 12, ey + 6,
            fill='#000000', width=2
        )
        self.canvas.create_line(
            ex + 14, ey + 6, ex + 22, ey + 8,
            fill='#000000', width=2
        )
    
    def draw_goal_flag(self):
        gx, gy = self.goal['x'], self.goal['y']
        
        self.canvas.create_rectangle(
            gx, gy + self.goal['h'] - 10,
            gx + 15, gy + self.goal['h'],
            fill='#444444', outline='#222222', width=2
        )
        
        self.canvas.create_rectangle(
            gx + 5, gy,
            gx + 10, gy + self.goal['h'],
            fill='#888888', outline='#666666', width=1
        )
        
        self.canvas.create_oval(
            gx + 2, gy - 8,
            gx + 13, gy + 3,
            fill='#FFD700', outline='#DAA520', width=2
        )
        
        self.flag_animation = (self.flag_animation + 1) % 20
        wave = 2 if self.flag_animation < 10 else -2
        
        flag_points = [
            gx + 10, gy + 5,
            gx + 35 + wave, gy + 15,
            gx + 10, gy + 30
        ]
        self.canvas.create_polygon(
            flag_points,
            fill='#32CD32', outline='#228B22', width=2
        )
        
        self.canvas.create_text(
            gx + 22, gy + 17,
            text="★", fill='#FFFF00',
            font=self.font_small
        )
    
    def draw_bush(self, x, y):
        self.canvas.create_oval(x - 20, y - 15, x + 20, y + 5, fill='#228B22', outline='')
        self.canvas.create_oval(x - 35, y - 10, x - 5, y + 5, fill='#228B22', outline='')
        self.canvas.create_oval(x + 5, y - 10, x + 35, y + 5, fill='#228B22', outline='')
    
    def draw_player(self):
        self.draw_player_sprite(
            self.player_x, self.player_y,
            self.anim_state, self.player_facing_right
        )
    
    def draw_player_sprite(self, x, y, state, facing_right):
        if state == AnimState.DYING:
            self.draw_death_sprite(x, y)
            return
        
        # Body
        self.canvas.create_rectangle(
            x + 4, y + 14,
            x + self.PLAYER_WIDTH - 4, y + 26,
            fill=self.COLOR_PLAYER_BODY, outline=self.COLOR_PLAYER_BODY_DARK, width=1
        )
        
        # Overalls
        self.canvas.create_rectangle(
            x + 4, y + 22,
            x + self.PLAYER_WIDTH - 4, y + self.PLAYER_HEIGHT - 6,
            fill=self.COLOR_PLAYER_OVERALLS, outline='#003366', width=1
        )
        
        # Straps
        self.canvas.create_rectangle(
            x + 8, y + 16, x + 12, y + 24,
            fill=self.COLOR_PLAYER_OVERALLS, outline=''
        )
        self.canvas.create_rectangle(
            x + self.PLAYER_WIDTH - 12, y + 16,
            x + self.PLAYER_WIDTH - 8, y + 24,
            fill=self.COLOR_PLAYER_OVERALLS, outline=''
        )
        
        # Head
        self.canvas.create_oval(
            x + 4, y,
            x + self.PLAYER_WIDTH - 4, y + 16,
            fill=self.COLOR_PLAYER_FACE, outline='#DEB887', width=1
        )
        
        # Cap
        cap_x = x + 2 if facing_right else x - 2
        self.canvas.create_arc(
            x + 2, y - 4,
            x + self.PLAYER_WIDTH - 2, y + 10,
            start=0, extent=180,
            fill=self.COLOR_PLAYER_BODY, outline=self.COLOR_PLAYER_BODY_DARK
        )
        
        # Cap brim
        brim_start = x + self.PLAYER_WIDTH - 6 if facing_right else x - 4
        self.canvas.create_rectangle(
            brim_start, y + 4,
            brim_start + 10, y + 8,
            fill=self.COLOR_PLAYER_BODY, outline=''
        )
        
        # Eye
        eye_x = x + 16 if facing_right else x + 8
        self.canvas.create_oval(
            eye_x, y + 6,
            eye_x + 5, y + 11,
            fill='#FFFFFF', outline='#000000'
        )
        
        # Pupil
        pupil_offset = 1 if facing_right else -1
        self.canvas.create_oval(
            eye_x + 1 + pupil_offset, y + 7,
            eye_x + 4 + pupil_offset, y + 10,
            fill='#000000', outline=''
        )
        
        # Mustache
        mustache_x = x + 10 if facing_right else x + 6
        self.canvas.create_arc(
            mustache_x, y + 10,
            mustache_x + 12, y + 18,
            start=180, extent=180,
            fill=self.COLOR_PLAYER_HAIR, outline=''
        )
        
        # Arms
        if state == AnimState.RUNNING:
            arm_offset = 4 if (self.anim_frame // 5) % 2 == 0 else -4
            self.canvas.create_rectangle(
                x - 2, y + 16 + arm_offset,
                x + 4, y + 24 + arm_offset,
                fill=self.COLOR_PLAYER_FACE, outline=''
            )
            self.canvas.create_rectangle(
                x + self.PLAYER_WIDTH - 4, y + 16 - arm_offset,
                x + self.PLAYER_WIDTH + 2, y + 24 - arm_offset,
                fill=self.COLOR_PLAYER_FACE, outline=''
            )
        elif state == AnimState.JUMPING:
            self.canvas.create_rectangle(
                x - 2, y + 10, x + 4, y + 18,
                fill=self.COLOR_PLAYER_FACE, outline=''
            )
            self.canvas.create_rectangle(
                x + self.PLAYER_WIDTH - 4, y + 10,
                x + self.PLAYER_WIDTH + 2, y + 18,
                fill=self.COLOR_PLAYER_FACE, outline=''
            )
        else:
            self.canvas.create_rectangle(
                x - 2, y + 16, x + 4, y + 24,
                fill=self.COLOR_PLAYER_FACE, outline=''
            )
            self.canvas.create_rectangle(
                x + self.PLAYER_WIDTH - 4, y + 16,
                x + self.PLAYER_WIDTH + 2, y + 24,
                fill=self.COLOR_PLAYER_FACE, outline=''
            )
        
        # Legs
        if state == AnimState.RUNNING:
            leg_offset = 3 if (self.anim_frame // 5) % 2 == 0 else -3
            self.canvas.create_rectangle(
                x + 6, y + self.PLAYER_HEIGHT - 6 + leg_offset,
                x + 12, y + self.PLAYER_HEIGHT,
                fill='#4A2C0A', outline=''
            )
            self.canvas.create_rectangle(
                x + self.PLAYER_WIDTH - 12, y + self.PLAYER_HEIGHT - 6 - leg_offset,
                x + self.PLAYER_WIDTH - 6, y + self.PLAYER_HEIGHT,
                fill='#4A2C0A', outline=''
            )
        else:
            self.canvas.create_rectangle(
                x + 6, y + self.PLAYER_HEIGHT - 6,
                x + 12, y + self.PLAYER_HEIGHT,
                fill='#4A2C0A', outline=''
            )
            self.canvas.create_rectangle(
                x + self.PLAYER_WIDTH - 12, y + self.PLAYER_HEIGHT - 6,
                x + self.PLAYER_WIDTH - 6, y + self.PLAYER_HEIGHT,
                fill='#4A2C0A', outline=''
            )
    
    def draw_death_sprite(self, x, y):
        if (self.death_anim_counter // 5) % 2 == 0:
            self.canvas.create_rectangle(
                x + 4, y + 14,
                x + self.PLAYER_WIDTH - 4, y + self.PLAYER_HEIGHT - 6,
                fill=self.COLOR_PLAYER_BODY, outline=self.COLOR_PLAYER_BODY_DARK, width=1
            )
            
            self.canvas.create_oval(
                x + 4, y,
                x + self.PLAYER_WIDTH - 4, y + 16,
                fill=self.COLOR_PLAYER_FACE, outline='#DEB887', width=1
            )
            
            self.canvas.create_text(x + 10, y + 8, text="X", fill='#000000', font=self.font_small)
            self.canvas.create_text(x + 18, y + 8, text="X", fill='#000000', font=self.font_small)
            
            self.canvas.create_arc(
                x + 8, y + 10,
                x + 20, y + 18,
                start=0, extent=180,
                fill='#000000', outline=''
            )
    
    def render_ui(self):
        """Render UI with lives counter"""
        self.canvas.create_rectangle(0, 0, self.WINDOW_WIDTH, 45, fill=self.COLOR_UI_BG, outline='')
        self.canvas.create_rectangle(0, 45, self.WINDOW_WIDTH, 48, fill='#FFD700', outline='')
        
        self.canvas.create_text(80, 24, text=f"★ {self.score}", fill='#FFD700', font=self.font_medium)
        self.canvas.create_text(220, 24, text=f"● {self.coins_collected}", fill='#FFD700', font=self.font_medium)
        
        # LIVES DISPLAY
        hearts = "♥" * self.player_lives + "♡" * (3 - self.player_lives)
        self.canvas.create_text(380, 24, text=hearts, fill='#FF0000', font=self.font_medium)
        
        # Display lives count as number too
        self.canvas.create_text(430, 24, text=f"({self.player_lives}/3)", 
                               fill='#FFFFFF', font=self.font_small)
        
        self.canvas.create_text(520, 24, text=f"LEVEL {self.current_level}/5", 
                               fill='#00FF00', font=self.font_medium)
        
        elapsed = int(time.time() - self.start_time)
        minutes, seconds = elapsed // 60, elapsed % 60
        self.canvas.create_text(680, 24, text=f"⏱ {minutes:02d}:{seconds:02d}", 
                               fill='#FFFFFF', font=self.font_medium)
        
        # Display username in UI
        username = self.user_data.get('username', 'Player')
        self.canvas.create_text(self.WINDOW_WIDTH - 100, 24, text=f"👤 {username[:10]}",
                               fill='#00FFFF', font=self.font_small)
        
        self.canvas.create_rectangle(0, self.WINDOW_HEIGHT - 25, self.WINDOW_WIDTH, self.WINDOW_HEIGHT,
                                   fill=self.COLOR_UI_BG, outline='')
        self.canvas.create_text(self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT - 12,
                               text="A/← LEFT | D/→ RIGHT | W/SPACE JUMP | P PAUSE | ESC MENU",
                               fill='#888888', font=self.font_small)
    
    # ========== GAME LOOP ==========
    def game_loop(self):
        """Main game loop - FIXED: Proper game loop control"""
        if not self.is_game_loop_running:
            return
        
        if self.game_state in [GameState.MENU, GameState.GAME_OVER, GameState.VICTORY]:
            self.is_game_loop_running = False
            return
        
        self.frame_count += 1
        
        if self.game_state == GameState.PLAYING:
            self.update_physics()
            self.update_enemies()
            self.update_coins()
            self.check_goal()
            self.time_played += 1 / self.FPS
        elif self.game_state == GameState.DYING:
            self.update_death_animation()
        
        self.render()
        
        # Schedule next frame ONLY if game loop is still running
        if self.is_game_loop_running:
            self.game_loop_id = self.root.after(self.FRAME_DELAY, self.game_loop)
    
    # ========== LEADERBOARD SCREEN ==========
    def show_leaderboard_screen(self):
        """Show leaderboard screen - FIXED: Properly stop game loop"""
        # Stop game loop before showing leaderboard
        self.stop_game_loop()
        
        self.game_state = GameState.MENU
        self.clear_ui_buttons()
        self.canvas.delete('all')
        
        self.canvas.create_rectangle(0, 0, self.WINDOW_WIDTH, self.WINDOW_HEIGHT,
                                   fill='#1a1a2e', outline='')
        
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 50,
                               text="🏆 LEADERBOARD 🏆",
                               fill='#FFD700', font=self.font_title)
        
        self.canvas.create_text(80, 100, text="RANK", fill='#888888', font=self.font_small)
        self.canvas.create_text(200, 100, text="NAME", fill='#888888', font=self.font_small)
        self.canvas.create_text(350, 100, text="SCORE", fill='#888888', font=self.font_small)
        self.canvas.create_text(450, 100, text="LEVEL", fill='#888888', font=self.font_small)
        self.canvas.create_text(550, 100, text="COINS", fill='#888888', font=self.font_small)
        self.canvas.create_text(680, 100, text="DATE", fill='#888888', font=self.font_small)
        
        self.canvas.create_line(50, 120, 750, 120, fill='#FFD700', width=2)
        
        if not self.leaderboard:
            self.canvas.create_text(self.WINDOW_WIDTH // 2, 250,
                                   text="No scores yet!\nBe the first to play!",
                                   fill='#888888', font=self.font_medium)
        else:
            for i, entry in enumerate(self.leaderboard[:10]):
                y = 150 + i * 35
                
                if i == 0:
                    color = '#FFD700'
                    medal = "🥇"
                elif i == 1:
                    color = '#C0C0C0'
                    medal = "🥈"
                elif i == 2:
                    color = '#CD7F32'
                    medal = "🥉"
                else:
                    color = '#FFFFFF'
                    medal = f"{i+1}."
                
                # Highlight current player's score
                if entry['name'] == self.user_data.get('username'):
                    color = '#00FFFF'
                    self.canvas.create_rectangle(40, y-15, 760, y+15, outline='#00FFFF', width=1)
                
                self.canvas.create_text(80, y, text=medal, fill=color, font=self.font_medium)
                self.canvas.create_text(200, y, text=entry['name'][:12], fill=color, font=self.font_medium)
                self.canvas.create_text(350, y, text=str(entry['score']), fill=color, font=self.font_medium)
                self.canvas.create_text(450, y, text=str(entry.get('level', '?')), fill=color, font=self.font_medium)
                self.canvas.create_text(550, y, text=str(entry.get('coins', '?')), fill=color, font=self.font_medium)
                self.canvas.create_text(680, y, text=entry.get('date', 'N/A')[:10], fill='#888888', font=self.font_small)
        
        back_btn = tk.Button(
            self.root, text="← BACK TO MENU", command=self.show_main_menu,
            font=self.font_medium, bg='#666666', fg='white',
            width=18, pady=8
        )
        self.canvas.create_window(self.WINDOW_WIDTH // 2, self.WINDOW_HEIGHT - 60,
                                 window=back_btn)
        self.ui_buttons.append(back_btn)
    
    # ========== PAUSE MENU ==========
    def show_pause_menu(self):
        self.stop_game_loop()  # Stop game loop before showing pause menu
        self.game_state = GameState.PAUSED
        self.save_game_to_db()
        
        menu_window = tk.Toplevel(self.root)
        menu_window.title("PAUSE MENU")
        menu_window.resizable(False, False)
        menu_window.configure(bg=self.COLOR_UI_BG)
        menu_window.transient(self.root)
        menu_window.grab_set()
        
        menu_window.geometry("320x500")
        x = self.root.winfo_x() + (self.WINDOW_WIDTH - 320) // 2
        y = self.root.winfo_y() + (self.WINDOW_HEIGHT - 500) // 2
        menu_window.geometry(f"320x500+{x}+{y}")
        
        tk.Label(menu_window, text="⏸ PAUSED", font=self.font_large,
                bg=self.COLOR_UI_BG, fg='#FFD700').pack(pady=20)
        
        tk.Button(menu_window, text="▶ RESUME", font=self.font_medium,
                 command=lambda: self.resume_from_menu(menu_window),
                 bg='#228B22', fg='white', width=18, pady=8).pack(pady=10)
        
        tk.Button(menu_window, text="💾 SAVE GAME", font=self.font_medium,
                 command=lambda: self.save_and_notify(menu_window),
                 bg='#0055A4', fg='white', width=18, pady=8).pack(pady=10)
        
        tk.Button(menu_window, text="🔄 RESTART LEVEL", font=self.font_medium,
                 command=lambda: self.restart_level_from_menu(menu_window),
                 bg='#DAA520', fg='white', width=18, pady=8).pack(pady=10)
        
        tk.Button(menu_window, text="🏆 LEADERBOARD", font=self.font_medium,
                 command=lambda: self.show_leaderboard_popup(menu_window),
                 bg='#8B4513', fg='white', width=18, pady=8).pack(pady=10)
        
        tk.Button(menu_window, text="✖ QUIT TO MENU", font=self.font_medium,
                 command=lambda: self.quit_to_menu(menu_window),
                 bg='#8B0000', fg='white', width=18, pady=8).pack(pady=10)
        
        stats_frame = tk.Frame(menu_window, bg=self.COLOR_UI_ACCENT, padx=15, pady=10)
        stats_frame.pack(pady=20, padx=20, fill='x')
        
        tk.Label(stats_frame, text="CURRENT STATS", font=self.font_medium,
                bg=self.COLOR_UI_ACCENT, fg='#FFD700').pack()
        
        stats = [
            f"Level: {self.current_level}/5",
            f"Score: {self.score}",
            f"Coins: {self.coins_collected}",
            f"Lives: {self.player_lives}/3",
            f"Deaths: {self.total_deaths}",
            f"Enemies: {self.enemies_defeated}",
            f"Player: {self.user_data.get('username', 'Player')}"
        ]
        
        for stat in stats:
            tk.Label(stats_frame, text=stat, font=self.font_small,
                    bg=self.COLOR_UI_ACCENT, fg='#FFFFFF').pack()
    
    def resume_from_menu(self, window):
        window.destroy()
        self.game_state = GameState.PLAYING
        self.start_game_loop()  # Restart game loop
    
    def save_and_notify(self, window):
        self.save_game_to_db()
        messagebox.showinfo("Game Saved", "Progress has been saved!")
    
    def restart_level_from_menu(self, window):
        window.destroy()
        self.load_level(self.current_level)
        self.game_state = GameState.PLAYING
        self.start_game_loop()  # Restart game loop
    
    def show_leaderboard_popup(self, parent_window):
        lb_window = tk.Toplevel(parent_window)
        lb_window.title("LEADERBOARD")
        lb_window.configure(bg=self.COLOR_UI_BG)
        lb_window.geometry("300x400")
        
        tk.Label(lb_window, text="🏆 TOP SCORES 🏆", font=self.font_large,
                bg=self.COLOR_UI_BG, fg='#FFD700').pack(pady=15)
        
        self.display_leaderboard_in_widget(lb_window)
        
        tk.Button(lb_window, text="CLOSE", command=lb_window.destroy,
                 font=self.font_medium, bg='#666666', fg='white', pady=5).pack(pady=15)
    
    def quit_to_menu(self, window):
        self.save_game_to_db()
        window.destroy()
        self.show_main_menu()
    
    def display_leaderboard_in_widget(self, parent):
        if not self.leaderboard:
            tk.Label(parent, text="No scores yet!", font=self.font_small,
                    bg=self.COLOR_UI_BG, fg='#888888').pack()
            return
        
        for i, entry in enumerate(self.leaderboard[:5]):
            if i == 0:
                color = '#FFD700'
            elif i == 1:
                color = '#C0C0C0'
            elif i == 2:
                color = '#CD7F32'
            else:
                color = '#FFFFFF'
            
            # Highlight current player
            if entry['name'] == self.user_data.get('username'):
                color = '#00FFFF'
            
            tk.Label(parent, text=f"{i+1}. {entry['name']}: {entry['score']}",
                    font=self.font_small, bg=self.COLOR_UI_BG, fg=color).pack()
    
    # ========== VICTORY SCREEN ==========
    def show_victory(self):
        """Show victory screen"""
        print("🎊 Showing VICTORY screen!")
        
        self.game_state = GameState.VICTORY
        self.clear_ui_buttons()
        self.canvas.delete('all')
        
        self.canvas.create_rectangle(0, 0, self.WINDOW_WIDTH, self.WINDOW_HEIGHT,
                                   fill='#1a1a2e', outline='')
        
        for _ in range(30):
            x = random.randint(0, self.WINDOW_WIDTH)
            y = random.randint(0, self.WINDOW_HEIGHT)
            color = random.choice(['#FFD700', '#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4'])
            self.canvas.create_text(x, y, text="★", fill=color, font=self.font_small)
        
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 80,
                               text="🎉 CONGRATULATIONS! 🎉",
                               fill='#00FF00', font=self.font_title)
        
        username = self.user_data.get('username', 'Player')
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 130,
                               text=f"VICTORY, {username}!",
                               fill='#FFD700', font=self.font_large)
        
        self.draw_player_sprite(self.WINDOW_WIDTH // 2 - 14, 160, AnimState.JUMPING, True)
        
        elapsed = int(time.time() - self.start_time)
        stats = [
            f"🏆 Final Score: {self.score}",
            f"💰 Total Coins: {self.coins_collected}",
            f"👾 Enemies Defeated: {self.enemies_defeated}",
            f"💀 Total Deaths: {self.total_deaths}",
            f"⏱ Time: {elapsed}s",
            f"🌟 PERFECT GAME!"
        ]
        
        for i, stat in enumerate(stats):
            self.canvas.create_text(self.WINDOW_WIDTH // 2, 250 + i * 30,
                                   text=stat, fill='#FFFFFF', font=self.font_medium)
        
        self.canvas.create_text(self.WINDOW_WIDTH // 2, 450,
                               text="🏆 LEADERBOARD 🏆",
                               fill='#FFD700', font=self.font_medium)
        
        for i, entry in enumerate(self.leaderboard[:3]):
            color = '#FFD700' if i == 0 else '#C0C0C0' if i == 1 else '#CD7F32'
            self.canvas.create_text(self.WINDOW_WIDTH // 2, 480 + i * 25,
                                   text=f"{i+1}. {entry['name']}: {entry['score']}",
                                   fill=color, font=self.font_small)
        
        restart_btn = tk.Button(
            self.root, text="🔄 PLAY AGAIN", command=self.start_new_game,
            font=self.font_medium, bg='#228B22', fg='white',
            width=15, pady=8
        )
        self.canvas.create_window(self.WINDOW_WIDTH // 2 - 100, self.WINDOW_HEIGHT - 40,
                                 window=restart_btn)
        self.ui_buttons.append(restart_btn)
        
        menu_btn = tk.Button(
            self.root, text="📋 MAIN MENU", command=self.show_main_menu,
            font=self.font_medium, bg='#0055A4', fg='white',
            width=15, pady=8
        )
        self.canvas.create_window(self.WINDOW_WIDTH // 2 + 100, self.WINDOW_HEIGHT - 40,
                                 window=menu_btn)
        self.ui_buttons.append(menu_btn)
        
        self.canvas.update()
    
    # ========== CLEANUP ==========
    def quit_game(self):
        self.save_game_to_db()
        self.stop_game_loop()
        self.root.destroy()
        sys.exit(0)
    
    def on_window_close(self):
        self.save_game_to_db()
        self.stop_game_loop()
        self.root.destroy()
        sys.exit(0)


# ========== MAIN ENTRY POINT ==========
def launch_game(user_data=None):
    """Launch the game with user data from login"""
    root = tk.Tk()
    
    # Use provided user data or default
    if not user_data:
        user_data = {'username': 'Guest'}
    
    try:
        game = RetroGame(root, user_data)
        root.mainloop()
    except Exception as e:
        messagebox.showerror("Error", f"Game error: {e}")
        sys.exit(1)


def main():
    """Backward compatibility - can be called directly"""
    import sys
    
    root = tk.Tk()
    
    # Get username from command line argument
    if len(sys.argv) > 1:
        # Username was passed as command line argument
        user_data = {'username': sys.argv[1]}
        print(f"✅ Using username from command line: {user_data['username']}")
    else:
        # No username passed, use Guest
        user_data = {'username': 'Guest'}
        print("⚠️  No username provided, using 'Guest'")
    
    try:
        game = RetroGame(root, user_data)
        root.mainloop()
    except Exception as e:
        messagebox.showerror("Error", f"Game error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()