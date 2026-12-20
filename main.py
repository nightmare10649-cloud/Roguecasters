import curses
import time
import random

ticks = 0
tick_time = 0.01

player = {
    "pos": [0, 0],
    "player": "@",
    "abilities": ["pyrocast"],
    "cooldown": 0,
    "max_cooldown": 5
}

structure_types = {
    "walls": ["#"],
    "exits": {"close": "X", "open": "O"},
    "walkables": ["."],
    "attacks": {"pyrocast": "+"}
}

current_room = None
projectiles = []

def check_collision(x, y):
    if current_room is None:
        return True
    grid_x = (x - 2) // 2
    grid_y = y - 1
    if 0 <= grid_y < len(current_room) and 0 <= grid_x < len(current_room[0]):
        return current_room[grid_y][grid_x] not in structure_types["walkables"]
    return True

def move(key, scr=None, dir=None):
    key = key.lower()
    x, y = player["pos"]
    if key == " ":
        attack(dir)
        return
    if key == "w":
        y -= 1
    elif key == "s":
        y += 1
    elif key == "a":
        x -= 2
    elif key == "d":
        x += 2

    if not check_collision(x, y):
        player["pos"] = [x, y]

def gen_room(rows, cols):
    walls = structure_types["walls"][0]
    ground = structure_types["walkables"][0]
    room = [[ground for _ in range(cols)] for _ in range(rows)]
    room[0] = [walls for _ in range(cols)]
    room[-1] = [walls for _ in range(cols)]
    for row in room:
        row[0] = walls
        row[-1] = walls
    room[0][cols // 2] = structure_types["exits"]["close"]
    return room

def draw(y, x, thing, scr, attr=0):
    try:
        scr.addstr(y, x, thing, attr)
    except curses.error:
        pass

def pdraw(y, x, room, scr):
    y_counter = 0
    for row in room:
        try:
            scr.addstr(y + y_counter, x, " ".join(row))
        except curses.error:
            pass
        y_counter += 1

def key_check(key):
    if len(key) == 1 and key.isprintable():
        return key
    return ""

def room_size():
    rows = random.randint(8, 13)
    while rows % 2 == 0:
        rows = random.randint(8, 13)
    cols = random.randint(17, 30) + rows // 3
    while cols % 2 == 0:
        cols = random.randint(17, 30)
    return rows, cols

def attack(dir):
    if player["cooldown"] <= 0:
        x, y = player["pos"]
        if dir == "w":
            y -= 1
        elif dir == "s":
            y += 1
        elif dir == "a":
            x -= 2
        elif dir == "d":
            x += 2

        if not check_collision(x, y):
            symbol = structure_types["attacks"][player["abilities"][0]]
            projectiles.append({"x": x, "y": y, "dir": dir, "symbol": symbol})
            player["cooldown"] = player["max_cooldown"]

def update_projectiles(scr, attr={}):
    active = []
    for p in projectiles:
        dx, dy = p["x"], p["y"]
        if p["dir"] == "w":
            dy -= 1
        elif p["dir"] == "s":
            dy += 1
        elif p["dir"] == "a":
            dx -= 2
        elif p["dir"] == "d":
            dx += 2

        if p["symbol"] == structure_types["attacks"]["pyrocast"]:
            draw(p["y"], p["x"], p["symbol"], scr, attr["pyrocast"])

        if not check_collision(dx, dy):
            p["x"], p["y"] = dx, dy
            active.append(p)
    projectiles[:] = active

def main(scr):
    global ticks, player, current_room
    curses.curs_set(0)
    scr.nodelay(True)

    if curses.has_colors():
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_RED, -1)
        curses.init_pair(2, curses.COLOR_YELLOW, -1)
        red_attr = curses.color_pair(1)
        yellow_attr = curses.color_pair(2)
    else:
        red_attr = 0
        yellow_attr = 0

    counter = 0
    key = ""
    last_time = time.perf_counter()

    rows, cols = room_size()
    units = ((rows - 2) * (cols - 2)) - 1

    start_y = 1
    start_x = 2
    middle_x = start_x + (cols // 2) * 2
    middle_y = start_y + (rows // 2)

    player["pos"][0] = middle_x
    player["pos"][1] = middle_y
    current_room = gen_room(rows, cols)

    direction_facing = "w"

    while key != "q":
        key = ""
        time.sleep(tick_time * 5)
        if time.perf_counter() - last_time >= 1.0:
            last_time = time.perf_counter()
            counter += 1
        try:
            key = scr.getkey()
            curses.flushinp()
            if key.lower() in ("w", "a", "s", "d"):
                direction_facing = key.lower()
        except curses.error:
            pass

        scr.refresh()
        time.sleep(tick_time)
        scr.erase()

        if player["cooldown"] > 0:
            player["cooldown"] -= 1

        pdraw(start_y, start_x, current_room, scr)
        draw(player["pos"][1], player["pos"][0], "@", scr, red_attr)
        move(key, scr, direction_facing)
        update_projectiles(scr, {"pyrocast": yellow_attr})

        cd_text = "READY" if player["cooldown"] == 0 else f"CD: {player['cooldown']}"
        draw(start_y + rows + 1, 0, f"{'=' * (cols * 2)} {ticks}", scr)
        draw(start_y + rows + 2, 0, f"> {key_check(key)}", scr)
        draw(start_y + rows + 2, 4, f"| SPACE: {player['abilities'][0]} ({cd_text})", scr)
        scr.refresh()

        ticks += 1

curses.wrapper(main)
