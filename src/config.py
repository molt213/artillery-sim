"""Game configuration constants."""

# Screen
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 800
FPS = 60
TITLE = "炮兵火控模拟系统 v1.0"

# Colors — CRT military green phosphor palette
BLACK = (5, 5, 5)
GREEN_BRIGHT = (0, 255, 65)
GREEN = (0, 220, 50)
GREEN_DIM = (0, 160, 30)
GREEN_DARK = (0, 80, 15)
GREEN_VERY_DARK = (0, 30, 5)
WHITE = (200, 200, 200)
RED = (255, 50, 50)
AMBER = (255, 180, 0)

# Layout
MAP_LEFT = 10
MAP_TOP = 40
MAP_WIDTH = 800
MAP_HEIGHT = 720
PANEL_LEFT = MAP_LEFT + MAP_WIDTH + 10
PANEL_TOP = 40
PANEL_WIDTH = SCREEN_WIDTH - PANEL_LEFT - 10
PANEL_HEIGHT = 720

STATUS_BAR_HEIGHT = 30
TOP_BAR_HEIGHT = 35

# Map
MAP_SIZE_M = 10000  # 10km x 10km
GRID_SIZE_M = 1000  # 1km grid
GRID_COLS = MAP_SIZE_M // GRID_SIZE_M  # 10
GRID_ROWS = MAP_SIZE_M // GRID_SIZE_M   # 10

# How to convert map meters to screen pixels
MAP_PIXEL_WIDTH = MAP_WIDTH
MAP_PIXEL_HEIGHT = MAP_HEIGHT
M_TO_PIXEL_X = MAP_PIXEL_WIDTH / MAP_SIZE_M
M_TO_PIXEL_Y = MAP_PIXEL_HEIGHT / MAP_SIZE_M

# Heightmap / terrain
CONTOUR_INTERVAL = 50  # meters between contour lines
HEIGHT_MIN = 0
HEIGHT_MAX = 500  # max terrain height in meters

# Howitzer
HOWITZER_X_M = 1000   # starting position in meters (1km from left)
HOWITZER_Y_M = MAP_SIZE_M // 2  # center vertically
MUZZLE_VELOCITY_BASE = 655  # m/s (152mm howitzer)
CHARGE_SPEED_MULTIPLIERS = {
    1: 0.20,
    2: 0.30,
    3: 0.40,
    4: 0.48,
    5: 0.55,
}
GRAVITY = 9.81  # m/s²

# Ammo
HE_RADIUS_KILL = 50   # meters
HE_RADIUS_DAMAGE = 100
AP_RADIUS_KILL = 5
AP_RADIUS_DAMAGE = 15

# Shell flight
TIME_SCALES = {0: 0, 1: 1.0, 2: 3.0, 3: 5.0, 4: 10.0}
TIME_SCALE_NAMES = {0: "暂停", 1: "1×", 2: "3×", 3: "5×", 4: "10×"}

# Tools
TOOL_PLOTTING_BOARD = 0
TOOL_FIRING_TABLE = 1
TOOL_SLIDE_RULE = 2
TOOL_FIRE_CONTROL = 3
TOOL_NAMES = ["射击图板", "射表", "计算尺", "火控计算机"]

HOWITZER_MOVE_SPEED = 10.0  # m/s (approximately 36 km/h off-road)

# Illumination shell
ILLUM_RADIUS = 1000       # meters
ILLUM_DURATION = 15.0     # seconds
