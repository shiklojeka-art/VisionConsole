# UI Theme Definitions for Vision Console

TERMINATOR_THEME = """
    QMainWindow { background-color: #050505; }
    QWidget { color: #ff0000; font-family: 'Consolas', 'Courier New', monospace; }
    QGroupBox { border: 2px solid #ff0000; border-radius: 0px; margin-top: 15px; padding-top: 10px; font-weight: bold; background-color: #0a0000; }
    QPushButton { 
        background-color: #200000; color: #ff0000; border: 1px solid #ff0000; padding: 10px; border-radius: 0px; font-weight: bold; 
    }
    QPushButton:hover { background-color: #400000; }
    QPushButton#stop { background-color: #ff0000; color: #000000; }
    QLineEdit, QTextEdit { 
        background-color: #100000; border: 1px solid #ff0000; color: #ff3333; 
    }
    QLabel#title { font-size: 22px; color: #ff0000; text-transform: uppercase; letter-spacing: 2px; }
"""

POKEMON_THEME = """
    QMainWindow { background-color: #ffcb05; }
    QWidget { color: #3d7dca; font-family: 'Arial Rounded MT Bold', 'Trebuchet MS', sans-serif; font-size: 13px; }
    QGroupBox { border: 3px solid #3d7dca; border-radius: 15px; margin-top: 15px; padding-top: 10px; font-weight: bold; background-color: white; }
    QPushButton { 
        background-color: #3d7dca; color: white; border: 2px solid #3d7dca; padding: 10px; border-radius: 20px; font-weight: bold; 
    }
    QPushButton:hover { background-color: #2a5a9a; }
    QPushButton#stop { background-color: #ee1515; }
    QLineEdit, QTextEdit { 
        background-color: #f0f0f0; border: 2px solid #ffcb05; border-radius: 8px; color: #3d7dca; 
    }
    QLabel#title { font-size: 20px; color: #3d7dca; }
"""

TELEGRAM_THEME = """
    QMainWindow { background-color: white; }
    QWidget { color: #222222; font-family: 'Segoe UI', 'Roboto', sans-serif; }
    QGroupBox { border: 1px solid #e1e4e8; border-radius: 10px; margin-top: 15px; padding-top: 10px; background-color: #f4f6fb; }
    QPushButton { 
        background-color: #24a1de; color: white; border: none; padding: 10px; border-radius: 5px; 
    }
    QPushButton:hover { background-color: #1c8ac0; }
    QPushButton#stop { background-color: #e53935; }
    QLineEdit, QTextEdit { 
        background-color: white; border: 1px solid #cbd3da; border-radius: 4px; padding: 5px; 
    }
    QLabel#title { font-size: 18px; color: #24a1de; font-weight: 500; }
"""

THEME_COLORS = {
    "Terminator": {
        "bbox": (255, 0, 0),
        "text_bg": (255, 0, 0),
        "text_fg": (0, 0, 0),
        "tracking": (150, 0, 0)
    },
    "Pokémon": {
        "bbox": (61, 125, 202),
        "text_bg": (255, 203, 5),
        "text_fg": (61, 125, 202),
        "tracking": (255, 203, 5)
    },
    "Telegram": {
        "bbox": (36, 161, 222),
        "text_bg": (36, 161, 222),
        "text_fg": (255, 255, 255),
        "tracking": (180, 180, 180)
    }
}
