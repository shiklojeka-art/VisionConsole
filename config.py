# Config
CONFIRMATION_THRESHOLD_FRAMES = 10  # How many frames to confirm
CONFIRMATION_TIME_SECONDS = 2.0     # Min time to confirm
IOU_THRESHOLD = 0.5                 # For tracking
N8N_WEBHOOK_URL = ""                # User must set this

# YOLO
YOLO_MODEL_PATH = "yolov8n.pt"      # Will download automatically if missing
TARGET_CLASSES = [0, 2, 7]          # COCO: Person, Car, Truck (adjust as needed)

# UI
DEFAULT_WINDOW_SIZE = (1280, 720)
FPS_LIMIT = 30
