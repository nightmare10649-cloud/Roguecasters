
import curses
import random
import time

ticks = 0
tick_time = 0.1

player = {
    "pos": [0, 0],
    "hp": 10,
    "max_hp": 10,
    "player": "@",
    "abilities": ["PYROCAST"],
    "current_ability": "PYROCAST",
    "cooldown": 0,
}

abilities = {
    "PYROCAST": {"symbol": "+", "cd": 3, "dmg": 1, "speed": 1, "pierce": False},
    "FROSTBITE": {"symbol": "*", "cd": 5, "dmg": 3, "speed": 1, "pierce": True},
    "ORTHOGONAL BLAST BLAST": {
        "symbol": "o",
        "cd": 7,
        "dmg": 2,
        "speed": 1,
        "pierce": False,
    },
    "VOID BULLET": {"symbol": "-", "cd": 7, "dmg": 5, "speed": 2, "pierce": False},
    "TRIPLE EMBERS": {
        "symbol": "~",
        "cd": 5,
        "dmg": 2,
        "speed": 2,
        "pierce": True,
    },
    "THUNDER PIERCE": {
        "symbol": "^",
        "cd": 10,
        "dmg": 5,
        "speed": 2,
        "pierce": True,
    },
}

tiles = {
    "walls": ["#"],
    "exits": {"close": "X", "open": "O"},
    "walkables": [".", "O", "=", "+"],
    "chests": ["="],
    "health": ["+"],
    "attacks": {k: v["symbol"] for k, v in abilities.items()},
}

room = None
shots = []
enemies = []
rooms = 0
new_spell = None
msg = "Kill da enemies."


def get_grid(x, y):
    return (x - 2) // 2, y - 1


def get_screen(gx, gy):
    return 2 + (gx * 2), 1 + gy


def blocked(x, y):
    if room is None:
        return True
    gx, gy = get_grid(x, y)
    if 0 <= gy < len(room) and 0 <= gx < len(room[0]):
        return room[gy][gx] not in tiles["walkables"]
    return True


def enemy_at(x, y):
    for e in enemies:
        if e["x"] == x and e["y"] == y:
            return True
    return False


def get_size():
    h = random.randint(11, 15)
    if h % 2 == 0:
        h += 1
    w = random.randint(23, 35)
    if w % 2 == 0:
        w += 1
    return h, w


def make_room(h, w):
    wall = tiles["walls"][0]
    ground = tiles["walkables"][0]
    new_room = [[ground for _ in range(w)] for _ in range(h)]
    new_room[0] = [wall for _ in range(w)]
    new_room[-1] = [wall for _ in range(w)]
    for row in new_room:
        row[0] = wall
        row[-1] = wall
    new_room[0][w // 2] = tiles["exits"]["close"]
    return new_room


def new_room_setup():
    global room, shots, enemies, player, new_spell
    shots.clear()
    enemies.clear()
    new_spell = None

    h, w = get_size()
    room = make_room(h, w)

    start_x, start_y = 2, 1
    player["pos"] = [start_x + (w // 2) * 2, start_y + (h - 3)]

    for _ in range(random.randint(3, 6)):
        while True:
            x, y = random.randint(1, w - 2), random.randint(2, h - 3)
            if (
                room[y][x] == "."
                and not (
                    abs(x - w // 2) <= 1
                    and abs(y - (h - 3)) <= 1
                )
            ):
                room[y][x] = "#"
                break

    if random.randint(1, 100) <= 80:
        while True:
            x, y = random.randint(1, w - 2), random.randint(2, h - 3)
            if room[y][x] == ".":
                room[y][x] = "+"
                break

    while True:
        x, y = random.randint(2, w - 3), random.randint(2, h - 3)
        sx, sy = get_screen(x, y)
        if [sx, sy] != player["pos"] and room[y][x] == ".":
            room[y][x] = tiles["chests"][0]
            break

    enemy_num = min(1 + (rooms // 2), 6)
    e_hp = 4 + (rooms // 2)

    for _ in range(enemy_num):
        while True:
            x, y = random.randint(2, w - 3), random.randint(2, h // 2)
            sx, sy = get_screen(x, y)
            if (
                [sx, sy] != player["pos"]
                and room[y][x] == "."
                and not enemy_at(sx, sy)
            ):
                enemies.append({
                    "x": sx,
                    "y": sy,
                    "hp": e_hp,
                    "move_cd": random.randint(3, 5),
                    "telegraph": None,
                    "telegraph_timer": 0,
                })
                break
    return h, w


def open_exit():
    for y in range(len(room)):
        for x in range(len(room[0])):
            if room[y][x] == tiles["exits"]["close"]:
                room[y][x] = tiles["exits"]["open"]


def open_chest(x, y):
    global msg, new_spell
    room[y][x] = "."
    other_spells = [a for a in abilities if a != player["current_ability"]]
    spell = random.choice(other_spells)
    new_spell = spell
    data = abilities[spell]
    dmg = data["dmg"] + (rooms // 2)
    msg = (
        f"Chest: {spell.upper()} (DMG:{dmg} CD:{data['cd']})? "
        f"Replace {player['current_ability'].upper()}? [Y/N]"
    )


def spell_prompt(key):
    global new_spell, msg
    k = key.lower()

    if k == "y":
        player["current_ability"] = new_spell
        player["abilities"] = [new_spell]
        player["cooldown"] = 0
        msg = f"New spell equipped: {new_spell.upper()}!"
        new_spell = None
    elif k == "n":
        msg = f"Kept {player['current_ability'].upper()}."
        new_spell = None


def move(key, facing):
    global rooms, msg
    key = key.lower()
    x, y = player["pos"]

    if key == " ":
        attack(facing)
        return None

    if key == "w":
        y -= 1
    elif key == "s":
        y += 1
    elif key == "a":
        x -= 2
    elif key == "d":
        x += 2
    else:
        return None

    if not blocked(x, y) and not enemy_at(x, y):
        player["pos"] = [x, y]
        gx, gy = get_grid(x, y)
        tile = room[gy][gx]

        if tile == tiles["chests"][0]:
            open_chest(gx, gy)
        elif tile == tiles["health"][0]:
            player["hp"] += player["max_hp"] // 2
            if player["hp"] > player["max_hp"]:
                player["hp"] = player["max_hp"]
            room[gy][gx] = "."
            msg = "Picked up potion, health restored."
        elif tile == tiles["exits"]["open"]:
            rooms += 1
            msg = f"All enemies in Room {rooms} killed."
            return new_room_setup()
    return None


def shoot(x, y, direction, ability):
    if not blocked(x, y):
        data = abilities[ability]
        sym = data["symbol"]
        if ability == "VOID BULLET" and direction in ("w", "s"):
            sym = "|"

        shots.append({
            "x": x,
            "y": y,
            "dir": direction,
            "symbol": sym,
            "dmg": data["dmg"] + (rooms // 2),
            "speed": data["speed"],
            "pierce": data["pierce"],
            "hit_ids": set(),
        })


def attack(direction):
    if player["cooldown"] > 0:
        return
    ability = player["current_ability"]
    data = abilities[ability]
    px, py = player["pos"]

    dirs = {"w": (0, -1), "s": (0, 1), "a": (-2, 0), "d": (2, 0)}
    dx, dy = dirs[direction]

    if ability == "ORTHOGONAL BLAST BLAST":
        for d, (ox, oy) in dirs.items():
            shoot(px + ox, py + oy, d, ability)
    elif ability == "TRIPLE EMBERS":
        shoot(px + dx, py + dy, direction, ability)
        if direction in ("w", "s"):
            shoot(px + dx - 2, py + dy, direction, ability)
            shoot(px + dx + 2, py + dy, direction, ability)
        else:
            shoot(px + dx, py + dy - 1, direction, ability)
            shoot(px + dx, py + dy + 1, direction, ability)
    else:
        shoot(px + dx, py + dy, direction, ability)

    player["cooldown"] = data["cd"]


def update_shots(scr, yellow):
    global msg
    active = []
    dirs = {"w": (0, -1), "s": (0, 1), "a": (-2, 0), "d": (2, 0)}

    for p in shots:
        alive = True
        for _ in range(p["speed"]):
            for e in enemies[:]:
                if (
                    e["x"] == p["x"]
                    and e["y"] == p["y"]
                    and id(e) not in p["hit_ids"]
                ):
                    e["hp"] -= p["dmg"]
                    p["hit_ids"].add(id(e))
                    if e["hp"] <= 0:
                        enemies.remove(e)
                        if not enemies:
                            open_exit()
                            msg = "Exit open."
                    if not p["pierce"]:
                        alive = False
                        break
            if not alive:
                break

            draw(p["y"], p["x"], p["symbol"], scr, yellow)

            dx, dy = dirs[p["dir"]]
            nx, ny = p["x"] + dx, p["y"] + dy
            if blocked(nx, ny):
                alive = False
                break
            p["x"], p["y"] = nx, ny

        if alive:
            active.append(p)

    shots[:] = active


def update_enemies(scr, magenta, red):
    global msg
    px, py = player["pos"]

    for e in enemies:
        if e["telegraph"] is not None:
            tx, ty = e["telegraph"]
            e["telegraph_timer"] -= 1
            if e["telegraph_timer"] <= 0:
                if [tx, ty] == player["pos"]:
                    player["hp"] -= 2
                    msg = "HIT! -2 HP."
                e["telegraph"] = None
                e["move_cd"] = 4
            else:
                draw(ty, tx, "!", scr, red | curses.A_BOLD)
            draw(e["y"], e["x"], "&", scr, magenta)
            continue

        e["move_cd"] -= 1
        if e["move_cd"] <= 0:
            dx = px - e["x"]
            dy = py - e["y"]

            if (abs(dx) == 2 and dy == 0) or (
                dx == 0 and abs(dy) == 1
            ):
                e["telegraph"] = (px, py)
                e["telegraph_timer"] = 3
            else:
                step_x = 2 if dx > 0 else (-2 if dx < 0 else 0)
                step_y = 1 if dy > 0 else (-1 if dy < 0 else 0)

                moves = []
                if abs(dx) >= abs(dy) * 2 and step_x != 0:
                    moves.append((e["x"] + step_x, e["y"]))
                if step_y != 0:
                    moves.append((e["x"], e["y"] + step_y))
                if step_x != 0 and (e["x"] + step_x, e["y"]) not in moves:
                    moves.append((e["x"] + step_x, e["y"]))

                for nx, ny in moves:
                    if (
                        not blocked(nx, ny)
                        and not enemy_at(nx, ny)
                        and [nx, ny] != player["pos"]
                    ):
                        e["x"], e["y"] = nx, ny
                        break
            e["move_cd"] = max(2, 5 - (rooms // 3))

        draw(e["y"], e["x"], "&", scr, magenta)


def draw(y, x, thing, scr, attr=0):
    try:
        scr.addstr(y, x, thing, attr)
    except curses.error:
        pass


def pdraw(y, x, grid, scr, colors):
    for ri, row in enumerate(grid):
        for ci, cell in enumerate(row):
            attr = 0
            if cell == tiles["chests"][0]:
                attr = colors["yellow"] | curses.A_BOLD
            elif cell == tiles["exits"]["open"]:
                attr = colors["blue"] | curses.A_BOLD
            elif cell == tiles["exits"]["close"]:
                attr = colors["red"] | curses.A_BOLD
            elif cell == tiles["health"][0]:
                attr = colors["green"] | curses.A_BOLD
            draw(y + ri, x + (ci * 2), cell, scr, attr)


def main(scr):
    global ticks, player, rooms, msg, new_spell
    curses.curs_set(0)
    scr.nodelay(True)

    if curses.has_colors():
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_RED, -1)
        curses.init_pair(2, curses.COLOR_YELLOW, -1)
        curses.init_pair(3, curses.COLOR_MAGENTA, -1)
        curses.init_pair(4, curses.COLOR_BLUE, -1)
        curses.init_pair(5, curses.COLOR_GREEN, -1)
        colors = {
            "red": curses.color_pair(1),
            "yellow": curses.color_pair(2),
            "magenta": curses.color_pair(3),
            "blue": curses.color_pair(4),
            "green": curses.color_pair(5),
        }
    else:
        colors = {
            "red": 0,
            "yellow": 0,
            "magenta": 0,
            "blue": 0,
            "green": 0,
        }

    h, w = new_room_setup()
    start_y, start_x = 1, 2
    facing = "w"

    while True:
        loop_start = time.perf_counter()
        key = ""
        try:
            key = scr.getkey()
            curses.flushinp()
            if new_spell is None and key.lower() in ("w", "a", "s", "d"):
                facing = key.lower()
        except curses.error:
            pass

        if key.lower() == "q":
            break

        if player["hp"] <= 0:
            scr.erase()
            draw(
                2,
                2,
                f"GAME OVER! Rooms: {rooms}",
                scr,
                colors["red"],
            )
            draw(4, 2, "Press R to restart or Q to quit.", scr)
            scr.refresh()
            if key.lower() == "r":
                rooms = 0
                player["hp"] = player["max_hp"]
                player["abilities"] = ["PYROCAST"]
                player["current_ability"] = "PYROCAST"
                player["cooldown"] = 0
                new_spell = None
                msg = "New run started!"
                h, w = new_room_setup()
            time.sleep(tick_time)
            continue

        scr.erase()

        if new_spell is not None:
            spell_prompt(key)
        else:
            if player["cooldown"] > 0:
                player["cooldown"] -= 1
            new_dims = move(key, facing)
            if new_dims:
                h, w = new_dims

        pdraw(start_y, start_x, room, scr, colors)

        if new_spell is None:
            update_shots(scr, colors["yellow"])
            update_enemies(scr, colors["magenta"], colors["red"])
        else:
            for p in shots:
                draw(p["y"], p["x"], p["symbol"], scr, colors["yellow"])
            for e in enemies:
                draw(e["y"], e["x"], "&", scr, colors["magenta"])

        draw(player["pos"][1], player["pos"][0], "@", scr, colors["red"])

        hud_y = start_y + h + 1
        cd_text = (
            "READY" if player["cooldown"] == 0 else f"CD:{player['cooldown']}"
        )
        spell = player["current_ability"].upper()
        dmg = abilities[player["current_ability"]]["dmg"] + (rooms // 2)

        draw(
            hud_y,
            0,
            f"Room: {rooms+1} | HP: {player['hp']}/{player['max_hp']} | Dmg: {dmg} | Enemies: {len(enemies)}",
            scr,
        )
        draw(
            hud_y + 1,
            0,
            f"Spell: {spell} ({cd_text}) | SPACE: Cast",
            scr,
        )
        draw(hud_y + 2, 0, f"> {msg}", scr, colors["yellow"])

        scr.refresh()
        ticks += 1

        elapsed = time.perf_counter() - loop_start
        if elapsed < tick_time:
            time.sleep(tick_time - elapsed)


curses.wrapper(main)
