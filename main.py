from machine import Pin, SoftI2C, PWM
import ssd1306
import time
import urandom

# OLED setup
i2c = SoftI2C(scl=Pin(15), sda=Pin(14))
WIDTH = 128
HEIGHT = 64
oled = ssd1306.SSD1306_I2C(WIDTH, HEIGHT, i2c)

# Buttons
btn_right = Pin(0, Pin.IN, Pin.PULL_UP)
btn_up    = Pin(1, Pin.IN, Pin.PULL_UP)
btn_left  = Pin(2, Pin.IN, Pin.PULL_UP)
btn_down  = Pin(3, Pin.IN, Pin.PULL_UP)

# Speaker for music
speaker = PWM(Pin(8))
speaker.duty_u16(0)

# Music notes (simplified Tetris theme)
notes = [659, 493, 523, 587, 523, 493, 440,
         440, 523, 659, 587, 523, 493,
         493, 523, 587, 659, 523, 440, 440]
durations = [0.15]*len(notes)
note_index = 0
last_note_time = time.ticks_ms()

def play_music_step():
    global note_index, last_note_time
    now = time.ticks_ms()
    if time.ticks_diff(now, last_note_time) > int(durations[note_index]*400):
        note_index = (note_index+1)%len(notes)
        last_note_time = now
        f = notes[note_index]
        if f>0:
            speaker.freq(f)
            speaker.duty_u16(2000)
        else:
            speaker.duty_u16(0)

# Game variables
CELL = 5
COLS = WIDTH//CELL
ROWS = (HEIGHT-10)//CELL
grid = [[0]*COLS for _ in range(ROWS)]
score = 0
wall_col = COLS//2  # vertical wall

# Rotation cooldown
rotate_cooldown = 0.3  # seconds
last_rotate = 0

# Tetris shapes
SHAPES = [
    [[1,1,1,1]],        # I
    [[1,1],[1,1]],      # O
    [[0,1,0],[1,1,1]],  # T
    [[1,0,0],[1,1,1]],  # J
    [[0,0,1],[1,1,1]],  # L
    [[1,1,0],[0,1,1]],  # S
    [[0,1,1],[1,1,0]]   # Z
]

# New piece generator
def new_piece():
    shape = urandom.choice(SHAPES)
    x = 0
    y = 0
    # start left of wall
    if shape[0][0] and len(shape[0]) + 0 > wall_col:
        x = wall_col - len(shape[0])
    return shape, x, y

current, px, py = new_piece()

# Collision check
def check_collision(shape, x, y):
    for r,row in enumerate(shape):
        for c,val in enumerate(row):
            if val:
                nx, ny = x+c, y+r
                if nx<0 or nx>=COLS or ny>=ROWS: return True
                if grid[ny][nx]: return True
                if nx==wall_col: return True
    return False

# Place piece
def place_piece(shape, x, y):
    for r,row in enumerate(shape):
        for c,val in enumerate(row):
            if val:
                grid[y+r][x+c] = 1

# Clear lines
def clear_lines():
    global grid, score
    new_grid = []
    cleared = 0
    for row in grid:
        if all(row[col] or col==wall_col for col in range(COLS)):
            cleared += 1
        else:
            new_grid.append(row)
    while len(new_grid)<ROWS:
        new_grid.insert(0,[0]*COLS)
    grid = new_grid
    score += cleared*100

# Draw everything
def draw():
    oled.fill(0)
    oled.text("Score:"+str(score),0,0)
    # wall
    oled.vline(wall_col*CELL, 0, HEIGHT, 1)
    # grid
    for r in range(ROWS):
        for c in range(COLS):
            if grid[r][c]:
                oled.fill_rect(c*CELL, r*CELL+10, CELL, CELL, 1)
    # current piece
    for r,row in enumerate(current):
        for c,val in enumerate(row):
            if val:
                oled.fill_rect((px+c)*CELL, (py+r)*CELL+10, CELL, CELL, 1)
    oled.show()

# Main loop
drop_timer = time.ticks_ms()
while True:
    now = time.ticks_ms()
    # Controls
    if not btn_left.value() and not check_collision(current, px-1, py):
        px -= 1
    if not btn_right.value() and not check_collision(current, px+1, py):
        px += 1
    if not btn_down.value() and not check_collision(current, px, py+1):
        py += 1
    if not btn_up.value():
        if time.ticks_diff(now, int(last_rotate*1000)) > int(rotate_cooldown*1000):
            rotated = [list(r) for r in zip(*current[::-1])]
            if not check_collision(rotated, px, py):
                current = rotated
            last_rotate = now/1000  # store in seconds

    # Gravity
    if time.ticks_diff(now, drop_timer) > 500:
        drop_timer = now
        if not check_collision(current, px, py+1):
            py += 1
        else:
            place_piece(current, px, py)
            clear_lines()
            current, px, py = new_piece()
            if check_collision(current, px, py):
                oled.fill(0)
                oled.text("GAME OVER",20,30)
                oled.show()
                speaker.duty_u16(0)
                while True: pass

    # Draw
    draw()
    play_music_step()
    time.sleep(0.02)
