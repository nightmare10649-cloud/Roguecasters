
import curses
import random
import time

ticks = 0
tick_time = 0.1

player = {
    "pos": [0, 0],
    "hp": 5,
    "max_hp": 5,
    "player": "@",
    "abilities": ["PYROCAST"],
    "current_ability": "PYROCAST",
    "cooldown": 0,
}

abilities = {
    "PYROCAST": {"symbol": "+", "cd": 3, "dmg": 1, "speed": 1, "pierce": False},
    "FROSTBITE": {"symbol": "*", "cd": 7, "dmg": 3, "speed": 1, "pierce": True},
    "ORTHONAGAL BLAST": {
        "symbol": "o",
        "cd": 7,
        "dmg": 2,
        "speed": 1,
        "pierce": False,
    },
    "VOID BULLET": {"symbol": "-", "cd": 8, "dmg": 5, "speed": 2, "pierce": False},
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

structure_types = {
    "walls": ["#"],
    "exits": {"close": "X", "open": "O"},
    "walkables": [".", "O", "="],
    "chests": ["="],
    "attacks": {k: v["symbol"] for k, v in abilities.items()},
}

current_room = None
projectiles = []
enemies = []
rooms_completed = 5
pending_spell = None
status_msg = "Kill da enemies."


def get_grid_coords(x, y):
    return (x - 2) // 2, y - 1


def get_screen_coords(gx, gy):
    return 2 + (gx * 2), 1 + gy


def check_collision(x, y):
    if current_room is None:
        return True
    gx, gy = get_grid_coords(x, y)
    if 0 <= gy < len(current_room) and 0 <= gx < len(current_room[0]):
        return current_room[gy][gx] not in structure_types["walkables"]
    return True


def is_enemy_at(x, y):
    for e in enemies:
        if e["x"] == x and e["y"] == y:
            return True
    return False


def room_size():
    rows = random.randint(11, 15)
    if rows % 2 == 0:
        rows += 1
    cols = random.randint(23, 35)
    if cols % 2 == 0:
        cols += 1
    return rows, cols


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


def setup_room():
    global current_room, projectiles, enemies, player, pending_spell
    projectiles.clear()
    enemies.clear()
    pending_spell = None

    rows, cols = room_size()
    current_room = gen_room(rows, cols)

    start_x, start_y = 2, 1
    player["pos"] = [start_x + (cols // 2) * 2, start_y + (rows - 3)]

    while True:
        cx, cy = random.randint(2, cols - 3), random.randint(2, rows - 3)
        sx, sy = get_screen_coords(cx, cy)
        if [sx, sy] != player["pos"]:
            current_room[cy][cx] = structure_types["chests"][0]
            break

    enemy_count = min(1 + (rooms_completed // 2), 6)
    enemy_hp = 4 + (rooms_completed // 2)

    for _ in range(enemy_count):
        while True:
            ex, ey = random.randint(2, cols - 3), random.randint(2, rows // 2)
            sx, sy = get_screen_coords(ex, ey)
            if (
                [sx, sy] != player["pos"]
                and current_room[ey][ex] == "."
                and not is_enemy_at(sx, sy)
            ):
                enemies.append({
                    "x": sx,
                    "y": sy,
                    "hp": enemy_hp,
                    "move_cd": random.randint(3, 5),
                    "telegraph": None,
                    "telegraph_timer": 0,
                })
                break
    return rows, cols


def unlock_exit():
    for r in range(len(current_room)):
        for c in range(len(current_room[0])):
            if current_room[r][c] == structure_types["exits"]["close"]:
                current_room[r][c] = structure_types["exits"]["open"]


def open_chest(gx, gy):
    global status_msg, pending_spell
    current_room[gy][gx] = "."
    other_spells = [a for a in abilities if a != player["current_ability"]]
    offered = random.choice(other_spells)
    pending_spell = offered
    info = abilities[offered]
    scaled_dmg = info["dmg"] + (rooms_completed // 2)
    status_msg = (
        f"Chest: {offered.upper()} (DMG:{scaled_dmg} CD:{info['cd']})? "
        f"Replace {player['current_ability'].upper()}? [Y/N]"
    )


def handle_spell_prompt(key):
    global pending_spell, status_msg
    k = key.lower()

    if k == "y":
        player["current_ability"] = pending_spell
        player["abilities"] = [pending_spell]
        player["cooldown"] = 0
        status_msg = f"New spell equipped: {pending_spell.upper()}!"
        pending_spell = None
    elif k == "n":
        status_msg = f"Kept {player['current_ability'].upper()}."
        pending_spell = None


def move(key, dir_facing):
    global rooms_completed, status_msg
    key = key.lower()
    x, y = player["pos"]

    if key == " ":
        attack(dir_facing)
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

    if not check_collision(x, y) and not is_enemy_at(x, y):
        player["pos"] = [x, y]
        gx, gy = get_grid_coords(x, y)
        tile = current_room[gy][gx]
        if tile == structure_types["chests"][0]:
            open_chest(gx, gy)
        elif tile == structure_types["exits"]["open"]:
            rooms_completed += 1
            status_msg = f"All enemies in Room {rooms_completed} killed."
            return setup_room()
    return None


def spawn_projectile(x, y, direction, ability):
    if not check_collision(x, y):
        data = abilities[ability]
        sym = data["symbol"]
        if ability == "VOID BULLET" and direction in ("w", "s"):
            sym = "|"

        projectiles.append({
            "x": x,
            "y": y,
            "dir": direction,
            "symbol": sym,
            "dmg": data["dmg"] + (rooms_completed // 2),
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

    offsets = {"w": (0, -1), "s": (0, 1), "a": (-2, 0), "d": (2, 0)}
    dx, dy = offsets[direction]

    if ability == "ORTHONAGAL BLAST":
        for d, (ox, oy) in offsets.items():
            spawn_projectile(px + ox, py + oy, d, ability)
    elif ability == "TRIPLE EMBERS":
        spawn_projectile(px + dx, py + dy, direction, ability)
        if direction in ("w", "s"):
            spawn_projectile(px + dx - 2, py + dy, direction, ability)
            spawn_projectile(px + dx + 2, py + dy, direction, ability)
        else:
            spawn_projectile(px + dx, py + dy - 1, direction, ability)
            spawn_projectile(px + dx, py + dy + 1, direction, ability)
    else:
        spawn_projectile(px + dx, py + dy, direction, ability)

    player["cooldown"] = data["cd"]


def update_projectiles(scr, yellow_attr):
    global status_msg
    active = []
    offsets = {"w": (0, -1), "s": (0, 1), "a": (-2, 0), "d": (2, 0)}

    for p in projectiles:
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
                            unlock_exit()
                            status_msg = "Exit open."
                    if not p["pierce"]:
                        alive = False
                        break
            if not alive:
                break

            draw(p["y"], p["x"], p["symbol"], scr, yellow_attr)

            dx, dy = offsets[p["dir"]]
            nx, ny = p["x"] + dx, p["y"] + dy
            if check_collision(nx, ny):
                alive = False
                break
            p["x"], p["y"] = nx, ny

        if alive:
            active.append(p)

    projectiles[:] = active


def update_enemies(scr, magenta_attr, red_attr):
    global status_msg
    px, py = player["pos"]

    for e in enemies:
        if e["telegraph"] is not None:
            tx, ty = e["telegraph"]
            e["telegraph_timer"] -= 1
            if e["telegraph_timer"] <= 0:
                if [tx, ty] == player["pos"]:
                    player["hp"] -= 2
                    status_msg = "Hit by enemy attack! -2 HP!"
                e["telegraph"] = None
                e["move_cd"] = 4
            else:
                draw(ty, tx, "!", scr, red_attr | curses.A_BOLD)
            draw(e["y"], e["x"], "&", scr, magenta_attr)
            continue

        e["move_cd"] -= 1
        if e["move_cd"] <= 0:
            dist_x = px - e["x"]
            dist_y = py - e["y"]

            if (abs(dist_x) == 2 and dist_y == 0) or (
                dist_x == 0 and abs(dist_y) == 1
            ):
                e["telegraph"] = (px, py)
                e["telegraph_timer"] = 3
            else:
                step_x = 2 if dist_x > 0 else (-2 if dist_x < 0 else 0)
                step_y = 1 if dist_y > 0 else (-1 if dist_y < 0 else 0)

                candidates = []
                if abs(dist_x) >= abs(dist_y) * 2 and step_x != 0:
                    candidates.append((e["x"] + step_x, e["y"]))
                if step_y != 0:
                    candidates.append((e["x"], e["y"] + step_y))
                if step_x != 0 and (e["x"] + step_x, e["y"]) not in candidates:
                    candidates.append((e["x"] + step_x, e["y"]))

                for nx, ny in candidates:
                    if (
                        not check_collision(nx, ny)
                        and not is_enemy_at(nx, ny)
                        and [nx, ny] != player["pos"]
                    ):
                        e["x"], e["y"] = nx, ny
                        break
            e["move_cd"] = max(2, 5 - (rooms_completed // 3))

        draw(e["y"], e["x"], "&", scr, magenta_attr)


def draw(y, x, thing, scr, attr=0):
    try:
        scr.addstr(y, x, thing, attr)
    except curses.error:
        pass


def pdraw(y, x, room, scr, colors):
    for r_idx, row in enumerate(room):
        for c_idx, cell in enumerate(row):
            attr = 0
            if cell == structure_types["chests"][0]:
                attr = colors["yellow"] | curses.A_BOLD
            elif cell == structure_types["exits"]["open"]:
                attr = colors["blue"] | curses.A_BOLD
            elif cell == structure_types["exits"]["close"]:
                attr = colors["red"] | curses.A_BOLD
            draw(y + r_idx, x + (c_idx * 2), cell, scr, attr)


def main(scr):
    global ticks, player, rooms_completed, status_msg, pending_spell
    curses.curs_set(0)
    scr.nodelay(True)

    if curses.has_colors():
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_RED, -1)
        curses.init_pair(2, curses.COLOR_YELLOW, -1)
        curses.init_pair(3, curses.COLOR_MAGENTA, -1)
        curses.init_pair(4, curses.COLOR_BLUE, -1)
        colors = {
            "red": curses.color_pair(1),
            "yellow": curses.color_pair(2),
            "magenta": curses.color_pair(3),
            "blue": curses.color_pair(4),
        }
    else:
        colors = {"red": 0, "yellow": 0, "magenta": 0, "blue": 0}

    rows, cols = setup_room()
    start_y, start_x = 1, 2
    direction_facing = "w"

    while True:
        loop_start = time.perf_counter()
        key = ""
        try:
            key = scr.getkey()
            curses.flushinp()
            if pending_spell is None and key.lower() in ("w", "a", "s", "d"):
                direction_facing = key.lower()
        except curses.error:
            pass

        if key.lower() == "q":
            break

        if player["hp"] <= 0:
            scr.erase()
            draw(
                2,
                2,
                f"GAME OVER! Rooms: {rooms_completed}",
                scr,
                colors["red"],
            )
            draw(4, 2, "Press R to restart or Q to quit.", scr)
            scr.refresh()
            if key.lower() == "r":
                rooms_completed = 0
                player["hp"] = player["max_hp"]
                player["abilities"] = ["PYROCAST"]
                player["current_ability"] = "PYROCAST"
                player["cooldown"] = 0
                pending_spell = None
                status_msg = "New run started!"
                rows, cols = setup_room()
            time.sleep(tick_time)
            continue

        scr.erase()

        if pending_spell is not None:
            handle_spell_prompt(key)
        else:
            if player["cooldown"] > 0:
                player["cooldown"] -= 1
            new_dims = move(key, direction_facing)
            if new_dims:
                rows, cols = new_dims

        pdraw(start_y, start_x, current_room, scr, colors)

        if pending_spell is None:
            update_projectiles(scr, colors["yellow"])
            update_enemies(scr, colors["magenta"], colors["red"])
        else:
            for p in projectiles:
                draw(p["y"], p["x"], p["symbol"], scr, colors["yellow"])
            for e in enemies:
                draw(e["y"], e["x"], "&", scr, colors["magenta"])

        draw(player["pos"][1], player["pos"][0], "@", scr, colors["red"])

        hud_y = start_y + rows + 1
        cd_text = (
            "READY" if player["cooldown"] == 0 else f"CD:{player['cooldown']}"
        )
        spell = player["current_ability"].upper()
        scaled_dmg = abilities[player["current_ability"]]["dmg"] + (rooms_completed // 2)

        draw(
            hud_y,
            0,
            f"Room: {rooms_completed+1} | HP: {player['hp']}/{player['max_hp']} | Dmg: {scaled_dmg} | Enemies: {len(enemies)}",
            scr,
        )
        draw(
            hud_y + 1,
            0,
            f"Spell: {spell} ({cd_text}) | SPACE: Cast",
            scr,
        )
        draw(hud_y + 2, 0, f"> {status_msg}", scr, colors["yellow"])

        scr.refresh()
        ticks += 1

        elapsed = time.perf_counter() - loop_start
        if elapsed < tick_time:
            time.sleep(tick_time - elapsed)


curses.wrapper(main)
 