"""Platform 8 — a first-person anomaly game built with Pyxel Cube 3."""
import math
import random
import pyxel
from pyxel.cube import Camera, Mat4, Node, Shading, Vec3

WIDTH, HEIGHT = 320, 240
STAGE_LENGTH = 42.0
CONNECTOR_LENGTH = 20.0
ANOMALY_CENTER = 30.0
START = 0.0
EXIT = 8
ANOMALIES = (
    "red_lamps", "missing_lamp", "open_door", "extra_door",
    "wrong_arrow", "dark_tiles", "wall_eyes", "tilted_sign",
    "red_floor", "low_ceiling",
)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def mat(x, y, z, rx=0, ry=0, rz=0):
    return (Mat4.from_translation(Vec3(x, y, z))
            * Mat4.from_euler(Vec3(rx, ry, rz)))


# A small, readable set of digits for signs in the world.
DIGITS = {
    "0": "ab cdef".replace(" ", ""), "1": "bc", "2": "abged",
    "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgecd",
    "7": "abc", "8": "abcdefg", "9": "abfgcd",
}
SEGMENTS = {
    "a": (0, 1, 1.0, .15), "g": (0, 0, 1.0, .15),
    "d": (0, -1, 1.0, .15), "f": (-.49, .5, .15, .85),
    "b": (.49, .5, .15, .85), "e": (-.49, -.5, .15, .85),
    "c": (.49, -.5, .15, .85),
}


class Leg(Node):
    def __init__(self, index):
        super().__init__()
        self.index = index
        x, z = corner(index)
        self.transform = mat(x, 0, z, ry=-90 if index % 2 else 0)
        self.anomaly = None
        # Draw the station information boards with Pyxel's own image API.
        self.poster = pyxel.Image(64, 40)
        p = self.poster
        p.cls(1)
        p.rect(2, 2, 60, 36, 6)
        p.rect(2, 2, 60, 9, 13)
        p.text(5, 4, "LINE 08  MAP", 7)
        p.line(7, 24, 55, 24, 12)
        p.line(19, 24, 29, 15, 12)
        p.line(29, 15, 43, 15, 12)
        for x in (8, 19, 32, 44, 55):
            p.circ(x, 24, 2, 10)
            p.pset(x, 24, 7)
        p.text(6, 30, "B2  /  PASSAGE", 1)

    def box_at(self, x, y, z, w, h, d, color, rx=0, ry=0, rz=0):
        self.box(mat(x, y, z, rx, ry, rz), Vec3(w, h, d), color)

    def digit(self, x, y, z, digit, scale, color):
        for s in DIGITS[digit]:
            dx, dy, w, h = SEGMENTS[s]
            self.box_at(x + dx * scale, y + dy * scale, z,
                        w * scale, h * scale, .018, color)

    def sign(self, z, tilted=False):
        # Hanging wayfinding sign, readable from both directions.
        tilt = 9 if tilted else 0
        self.box_at(0, 3.03, z, 2.65, .87, .16, 1, rz=tilt)
        for face_side in (-1, 1):
            self.box_at(0, 3.03, z + face_side * .09,
                        2.48, .70, .025, 13, rz=tilt)
            face = z + face_side * .12
            self.digit(0, 3.03, face, "8", .235, 0)
            for side in (-1, 1):
                self.box_at(side * .91, 3.03, face, .39, .07, .024, 0)
                self.box_at(side * 1.05, 3.10, face, .19, .065, .024, 0, rz=side * 38)
                self.box_at(side * 1.05, 2.96, face, .19, .065, .024, 0, rz=-side * 38)
        for x in (-1.02, 1.02):
            self.box_at(x, 3.7, z, .035, .58, .035, 5)

    def door(self, side, z, opened=False):
        x = side * 2.965
        self.box_at(x, 1.29, z, .085, 2.58, 1.28, 7)
        self.box_at(x - side * .055, 1.27, z, .055, 2.43, 1.08, 1)
        if opened:
            self.box_at(x - side * .09, 1.25, z, .055, 2.32, .94, 0)
            self.box_at(x - side * .30, 1.25, z + .48, .58, 2.32, .09, 5)
        else:
            self.box_at(x - side * .09, 1.29, z, .04, 2.30, .95, 3)
            self.box_at(x - side * .12, 1.78, z, .025, .32, .48, 1)
            self.box_at(x - side * .15, 1.18, z - .34, .08, .055, .19, 10)
        self.box_at(x - side * .10, 2.72, z, .05, .17, .47, 10)

    def information_board(self, side, z):
        self.box_at(side * 2.91, 1.93, z, .14, 1.05, 1.68, 5)
        self.shaded(False)
        self.plane(mat(side * 2.825, 1.93, z, ry=-side * 90),
                   self.poster, ((0., 0.), (1., 0.), (0., 1.), (1., 1.)),
                   1.53, .91)
        self.shaded(True)

    def on_draw(self):
        b = self.box_at
        a = self.anomaly

        if self.index % 2:
            self.draw_connector()
            return

        stage_center = STAGE_LENGTH / 2
        anomaly_center = ANOMALY_CENTER
        stage_depth = STAGE_LENGTH - 6.3
        b(0, -.13, stage_center, 6.3, .24, stage_depth, 5)
        b(0, 4.16, stage_center, 6.3, .25, stage_depth, 5)
        for side in (-1, 1):
            b(side * 3.14, 2, stage_center, .25, 4.2, STAGE_LENGTH - 6.3, 6)
            b(side * 2.98, .14, stage_center, .09, .26, STAGE_LENGTH - 6.3, 13)
            b(side * 2.98, 3.74, stage_center, .10, .18, STAGE_LENGTH - 6.3, 13)

        for i in range(3, int(STAGE_LENGTH) - 3):
            z = i + .5
            for col in range(6):
                x = col - 2.5
                shade = 6 if (i + col) % 2 else 5
                if a == "red_floor" and anomaly_center - 3 <= i <= anomaly_center + 2:
                    shade = 8 if (i + col) % 2 else 2
                b(x, .006, z, .984, .035, .984, shade)
                if a == "dark_tiles" and anomaly_center - 3 <= i <= anomaly_center + 2 and col in (2, 3):
                    b(x, .03, z, .96, .018, .96, 0)

            for side in (-1, 1):
                b(side * 2.65, .035, z, .30, .025, .98, 10)
                if i % 2 == 0:
                    for dz in (-.30, 0, .30):
                        b(side * 2.65, .055, z + dz, .17, .025, .055, 7)

                near_door = any(abs(z - door_z) < 1.0
                                for door_z in (10.0, STAGE_LENGTH - 10.0))
                if not near_door:
                    b(side * 2.995, 1.91, z, .06, 3.47, .98,
                      13 if i % 2 else 1)
                    b(side * 2.94, .63, z, .07, .08, 1.0, 5)
                if i % 4 == 0 and not near_door:
                    b(side * 2.88, 1.95, z, .25, 3.6, .18, 5)
                    b(side * 2.74, 1.95, z, .035, 3.3, .10, 6)

            b(0, 4.01, z, 5.9, .045, .98, 6 if i % 2 else 5)
            if i % 3 == 0:
                b(0, 3.91, z, 1.16, .17, 1.85, 1)
                self.shaded(False)
                lamp = 8 if a == "red_lamps" and abs(i - anomaly_center) <= 4 else 10
                if not (a == "missing_lamp" and anomaly_center - 6 <= i <= anomaly_center + 5):
                    b(0, 3.807, z, .91, .035, 1.60, lamp)
                    b(0, 3.78, z, .025, .025, 1.60, 12)
                self.shaded(True)

        for side in (-1, 1):
            for z in (10.0, STAGE_LENGTH - 10.0):
                self.door(side, z, a == "open_door" and side == 1 and z == STAGE_LENGTH - 10.0)
            self.information_board(side, stage_center)
        if a == "extra_door":
            self.door(-1, anomaly_center - 4.5)
        if a == "wall_eyes":
            for z in (anomaly_center - 3, anomaly_center, anomaly_center + 3):
                for dz in (-.30, .30):
                    b(2.91, 2.05, z + dz, .07, .30, .43, 7)
                    b(2.86, 2.05, z + dz, .05, .21, .15, 0)
        if a == "low_ceiling":
            b(0, 3.36, anomaly_center, 5.9, .20, 5.8, 5)
        self.sign(14.0)
        self.sign(anomaly_center, tilted=a == "tilted_sign")
        self.sign(STAGE_LENGTH - 6.0)
        self.junction()
        if a == "wrong_arrow":
            b(0, .052, anomaly_center + .3, .18, .025, 1.05, 8)
            b(-.22, .052, anomaly_center - .13, .16, .025, .68, 8, ry=-40)
            b(.22, .052, anomaly_center - .13, .16, .025, .68, 8, ry=40)


    def draw_connector(self):
        b = self.box_at
        b(0, -.13, 10, 6.3, .24, 14, 5)
        b(0, 4.16, 10, 6.3, .25, 14, 5)
        for side in (-1, 1):
            b(side * 3.14, 2, 10, .25, 4.2, 13.7, 6)
            b(side * 2.98, .14, 10.15, .09, .26, 13.7, 13)
            b(side * 2.98, 3.74, 10.15, .10, .18, 13.7, 13)

        for i in range(2, 19):
            z = i + .5
            for col in range(6):
                x = col - 2.5
                b(x, .006, z, .984, .035, .984,
                  6 if (i + col) % 2 else 5)
            if i < 17:
                for side in (-1, 1):
                    b(side * 2.65, .035, z, .30, .025, .98, 10)
                    b(side * 2.995, 1.95, z, .06, 3.5, .98,
                      13 if i % 2 else 1)
                    b(side * 2.94, .63, z, .07, .08, .98, 5)

            b(0, 4.01, z, 5.9, .045, .98, 6 if i % 2 else 5)
            if i % 3 == 0:
                b(0, 3.91, z, 1.16, .17, 1.85, 1)
                self.shaded(False)
                b(0, 3.807, z, .91, .035, 1.60, 10)
                b(0, 3.78, z, .025, .025, 1.60, 12)
                self.shaded(True)

        for i in range(2, 18, 4):
            z = i + .5
            for side in (-1, 1):
                b(side * 2.88, 1.95, z, .25, 3.8, .30, 5)
                b(side * 2.88, 3.88, z, .34, .12, .40, 6)
                b(side * 2.88, .04, z, .34, .12, .40, 6)

        self.junction_plain()

    def junction_plain(self):
        b = self.box_at
        closed_side = 1 if self.index % 2 else -1

        b(0, -.13, 0, 6.3, .24, 6.3, 5)
        b(0, 4.16, 0, 6.3, .25, 6.3, 5)

        for x in range(-3, 3):
            for z in range(-3, 3):
                shade = 6 if (x + z) % 2 else 5
                b(x + .5, .006, z + .5, .984, .035, .984, shade)
                b(x + .5, 4.025, z + .5, .984, .035, .984,
                  6 if (x + z) % 2 else 5)

        b(closed_side * 3.14, 2, 0, .25, 4.2, 6.3, 6)
        b(0, 2, -3.14, 6.3, 4.2, .25, 6)

        # Matching station wall panels around the turn.
        for z in (-2.35, -.8, .8, 2.35):
            b(closed_side * 2.99, 1.95, z, .06, 3.45, 1.42, 13)
            b(closed_side * 2.955, 1.95, z, .025, 2.9, .035, 7)
        for x in (-2.35, -.8, .8, 2.35):
            b(x, 1.95, -2.99, 1.42, 3.45, .06, 13)
            b(x, 1.95, -2.955, .035, 2.9, .025, 7)

        b(closed_side * 2.94, .63, 0, .07, .08, 5.95, 5)
        b(0, .63, -2.94, 5.95, .08, .07, 5)

        # Wall-side pillars only.
        for z in (-2.35, 2.35):
            b(closed_side * 2.84, 1.95, z, .28, 3.8, .32, 5)
            b(closed_side * 2.84, 3.88, z, .34, .12, .40, 6)
            b(closed_side * 2.84, .04, z, .34, .12, .40, 6)

        # Ceiling panels continue the same repeating pattern through the bend.
        for x in range(-2, 3):
            for z in range(-2, 3):
                b(x + .5, 4.025, z + .5, .94, .025, .94,
                  6 if (x + z) % 2 else 5)
        for x in (-2.5, 0, 2.5):
            b(x, 3.91, -1.45, .12, .16, 1.0, 1)
            self.shaded(False)
            b(x, 3.807, -1.45, .07, .025, .72, 10)
            self.shaded(True)

    def junction(self):
        b = self.box_at
        closed_side = 1 if self.index % 2 else -1

        b(0, -.13, 0, 6.3, .24, 6.3, 5)
        b(0, 4.16, 0, 6.3, .25, 6.3, 5)

        for x in range(-3, 3):
            for z in range(-3, 3):
                shade = 6 if (x + z) % 2 else 5
                b(x + .5, .006, z + .5, .984, .035, .984, shade)
                b(x + .5, 4.025, z + .5, .984, .035, .984,
                  6 if (x + z) % 2 else 5)

        # The two closed sides are kept flush; the other two sides remain open
        # so the connector and the station corridor meet without a wall lip.
        b(closed_side * 3.14, 2, 0, .25, 4.2, 6.3, 6)
        b(0, 2, -3.14, 6.3, 4.2, .25, 6)

        for z in (-2.35, -.8, .8, 2.35):
            b(closed_side * 2.99, 1.95, z, .06, 3.45, 1.42, 13)
            b(closed_side * 2.955, 1.95, z, .025, 2.9, .035, 7)
        for x in (-2.35, -.8, .8, 2.35):
            b(x, 1.95, -2.99, 1.42, 3.45, .06, 13)
            b(x, 1.95, -2.955, .035, 2.9, .025, 7)

        b(closed_side * 2.94, .63, 0, .07, .08, 5.95, 5)
        b(0, .63, -2.94, 5.95, .08, .07, 5)

        # Pillars stay against the closed walls, never in the walking lane.
        for z in (-2.35, 2.35):
            b(closed_side * 2.84, 1.95, z, .28, 3.8, .32, 5)
            b(closed_side * 2.84, 3.88, z, .34, .12, .40, 6)
            b(closed_side * 2.84, .04, z, .34, .12, .40, 6)

        # Ceiling tiles and recessed lights continue through the corner.
        for x in range(-2, 3):
            for z in range(-2, 3):
                b(x + .5, 4.025, z + .5, .94, .025, .94,
                  6 if (x + z) % 2 else 5)
        for x in (-2.5, 0, 2.5):
            b(x, 3.91, -1.45, .12, .16, 1.0, 1)
            self.shaded(False)
            b(x, 3.807, -1.45, .07, .025, .72, 10)
            self.shaded(True)


def segment_length(index):
    return STAGE_LENGTH if index % 2 == 0 else CONNECTOR_LENGTH


def corner(index):
    """World coordinates of the start of a leg, including negative indices."""
    x = 0.0
    z = 0.0
    if index > 0:
        for i in range(index):
            if i % 2 == 0:
                z += STAGE_LENGTH
            else:
                x -= CONNECTOR_LENGTH
    elif index < 0:
        for i in range(-1, index - 1, -1):
            if i % 2 == 0:
                z -= STAGE_LENGTH
            else:
                x += CONNECTOR_LENGTH
    return x, z


def local_position(index, x, z):
    ox, oz = corner(index)
    if index % 2:
        return z - oz, ox - x
    return x - ox, z - oz


def world_position(index, x, z):
    ox, oz = corner(index)
    if index % 2:
        return ox - z, oz + x
    return ox + x, oz + z


def walkable(index, x, z):
    # The path is the union of the straight corridors and their corner rooms.
    for i in range(index - 2, index + 3):
        lx, lz = local_position(i, x, z)
        if abs(lx) <= 2.55 and 0 <= lz <= segment_length(i):
            return True
        ox, oz = corner(i)
        if abs(x - ox) <= 2.55 and abs(z - oz) <= 2.55:
            return True
    return False


class World(Node):
    def __init__(self):
        super().__init__()
        self.camera = Camera()
        self.camera.clear_color = 0
        self.camera.fov = 72
        self.camera.near = .08
        self.camera.far = 65
        self.shading = Shading(pyxel.colors)
        self.shading.direction = Vec3(-.4, -1, -.3)
        self.legs = {}

    def sync(self, index, anomalies):
        wanted = set(range(index - 2, index + 3))
        for i in set(self.legs) - wanted:
            self.remove_child(self.legs.pop(i))
        for i in sorted(wanted):
            if i not in self.legs:
                self.legs[i] = Leg(i)
                self.add_child(self.legs[i])
            self.legs[i].anomaly = anomalies.get(i)


class Game:
    def __init__(self):
        pyxel.init(WIDTH, HEIGHT, title="Platform 8 | Pyxel Cube", fps=30,
                   quit_key=pyxel.KEY_ESCAPE)
        pyxel.mouse(True)
        # All audio is synthesized by Pyxel.
        pyxel.sounds[0].mml("T150 @1 V60 O4 C8 E8 G8")
        pyxel.sounds[1].mml("T140 @2 V65 O5 C8 E8 G4")
        pyxel.sounds[2].mml("T120 @0 V65 O3 G8 E8 C4")
        pyxel.sounds[3].mml("T120 @1 V25 O2 C8")
        self.world = World()
        self.logo = pyxel.Image(64, 10)
        self.logo.cls(0)
        self.logo.text(0, 1, "PLATFORM 8", 10)
        self.mode = "title"
        self.rng = random.Random()
        self.reset()

    def reset(self):
        self.floor = 0
        self.index = 0
        self.travel_dir = 1
        self.x, self.z = corner(0)
        self.yaw = 0.0
        self.pitch = 0.0
        self.walk = 0.0
        self.flash = 0
        self.message = ""
        self.flash_color = 7
        self.step_clock = 0
        self.mouse_prev = None
        self.anomalies = {0: None}
        self.populate_world()

    def populate_world(self):
        # Keep nearby passages stable while they are visible around a corner.
        for i in range(self.index - 2, self.index + 3):
            if i % 2 == 0 and i not in self.anomalies:
                self.anomalies[i] = self.choose_anomaly()
        self.anomalies = {
            i: a for i, a in self.anomalies.items() if abs(i - self.index) <= 2
        }
        self.world.sync(self.index, self.anomalies)

    def start(self):
        self.reset()
        self.mode = "play"
        pyxel.play(0, 0)

    def restart(self):
        self.start()

    def choose_anomaly(self):
        return None if self.rng.random() < .48 else self.rng.choice(ANOMALIES)

    def next_section(self, returned):
        completed_index = self.index
        has_anomaly = self.anomalies.get(completed_index) is not None
        correct = returned == has_anomaly

        self.floor = min(EXIT, self.floor + 1) if correct else 0

        # The passage just judged is reset to its ordinary state.
        # This prevents an old anomaly from remaining visible after a return.
        self.anomalies[completed_index] = None

        if self.floor == EXIT:
            self.mode = "win"
            pyxel.play(0, 1)
            return

        self.index += -self.travel_dir if returned else self.travel_dir
        if returned:
            self.travel_dir *= -1

        self.populate_world()
        self.flash = 42
        self.message = "PASSAGE CONFIRMED" if correct else "ROUTE RESET"
        self.flash_color = 11 if correct else 8
        pyxel.play(0, 1 if correct else 2)

    def check_boundary(self):
        for neighbor in (self.index + self.travel_dir, self.index - self.travel_dir):
            lx, lz = local_position(neighbor, self.x, self.z)
            length = segment_length(neighbor)
            entered = (3.05 < lz < length - 3.05
                       and abs(lx) <= 2.55)
            if not entered:
                continue

            returned = neighbor == self.index - self.travel_dir

            if self.index % 2 == 0 and neighbor % 2 == 1:
                self.next_section(returned=returned)
            else:
                self.index = neighbor
                self.populate_world()
            return

    def update(self):
        if pyxel.btnp(pyxel.KEY_R):
            self.restart()
            return
        if self.mode == "title":
            if pyxel.btnp(pyxel.KEY_RETURN) or pyxel.btnp(pyxel.KEY_SPACE) or pyxel.btnp(pyxel.MOUSE_BUTTON_LEFT):
                self.start()
            return
        if self.mode == "win":
            if pyxel.btnp(pyxel.KEY_RETURN) or pyxel.btnp(pyxel.KEY_SPACE):
                self.restart()
            return
        if pyxel.btnp(pyxel.KEY_TAB):
            self.mode = "pause" if self.mode == "play" else "play"
            return
        if self.mode != "play":
            return
        turn = (pyxel.btn(pyxel.KEY_LEFT) or pyxel.btn(pyxel.KEY_Q)) - (pyxel.btn(pyxel.KEY_RIGHT) or pyxel.btn(pyxel.KEY_E))
        self.yaw += turn * 2.8
        # Hold the left mouse button and drag to look around.
        if pyxel.btn(pyxel.MOUSE_BUTTON_LEFT):
            if self.mouse_prev is not None:
                self.yaw -= (pyxel.mouse_x - self.mouse_prev[0]) * .45
                self.pitch -= (pyxel.mouse_y - self.mouse_prev[1]) * .35
            self.mouse_prev = (pyxel.mouse_x, pyxel.mouse_y)
        else:
            self.mouse_prev = None
        self.pitch = clamp(self.pitch, -55, 55)
        self.yaw = (self.yaw + 180) % 360 - 180
        forward = (pyxel.btn(pyxel.KEY_W) or pyxel.btn(pyxel.KEY_UP)) - (pyxel.btn(pyxel.KEY_S) or pyxel.btn(pyxel.KEY_DOWN))
        strafe = pyxel.btn(pyxel.KEY_D) - pyxel.btn(pyxel.KEY_A)
        norm = max(1, math.hypot(forward, strafe))
        speed = .20 if pyxel.btn(pyxel.KEY_SHIFT) else .12
        angle = math.radians(self.yaw)
        dx = (math.sin(angle) * forward - math.cos(angle) * strafe) / norm
        dz = (math.cos(angle) * forward + math.sin(angle) * strafe) / norm
        nx, nz = self.x + dx * speed, self.z + dz * speed
        old_x, old_z = self.x, self.z
        # Resolve each axis separately so the player slides along walls.
        if walkable(self.index, nx, self.z):
            self.x = nx
        if walkable(self.index, self.x, nz):
            self.z = nz
        if self.x != old_x or self.z != old_z:
            self.walk += speed * 9
            self.step_clock += 1
            if self.step_clock % (12 if speed > .1 else 18) == 0:
                pyxel.play(3, 3)
            self.check_boundary()
        if self.flash > 0:
            self.flash -= 1

    def draw(self):
        bob = math.sin(self.walk * .9) * .018 if self.mode == "play" else 0
        eye = Vec3(self.x, 1.62 + bob, self.z)
        yaw = math.radians(self.yaw)
        pitch = math.radians(self.pitch)
        direction = Vec3(math.sin(yaw) * math.cos(pitch),
                         math.sin(pitch), math.cos(yaw) * math.cos(pitch))
        self.world.camera.transform = Mat4.look_at(eye, eye + direction)
        self.world.draw(0, 0, WIDTH, HEIGHT)
        # Subtle edge framing, status strip and aiming reticle.
        if self.mode == "title":
            pyxel.rect(24, 48, 272, 145, 0)
            pyxel.rectb(24, 48, 272, 145, 6)
            pyxel.rect(31, 56, 4, 39, 10)
            pyxel.text(43, 59, "PYXEL CUBE  /  FIRST PERSON", 6)
            pyxel.blt(75, 75, self.logo, 0, 0, 64, 10, 0, scale=2)
            pyxel.text(43, 94, "THE UNDERPASS", 7)
            pyxel.rectb(243, 61, 34, 34, 5)
            for y in (67, 76, 85):
                pyxel.rect(253, y, 14, 4, 10)
            for y in (71, 80):
                pyxel.rect(253, y, 4, 5, 10)
                pyxel.rect(263, y, 4, 5, 10)
            pyxel.line(39, 104, 280, 104, 5)
            pyxel.text(43, 114, "Find the changes in the passage.", 7)
            pyxel.text(43, 125, "Anomaly? Turn back. Clear? Go ahead.", 7)
            pyxel.text(43, 136, "Reach exit 8 to escape.", 7)
            pyxel.rect(42, 153, 236, 25, 3)
            pyxel.text(53, 159, "ENTER / SPACE   START", 10)
            pyxel.text(53, 169, "WASD MOVE   ARROWS / DRAG LOOK", 7)
            return
        if self.mode == "win":
            pyxel.rect(44, 70, 232, 100, 0)
            pyxel.rectb(44, 70, 232, 100, 10)
            pyxel.text(62, 84, "EXIT 8  /  REACHED", 10)
            pyxel.text(62, 102, "You found the way out.", 7)
            pyxel.text(62, 128, "ENTER / SPACE  PLAY AGAIN", 11)
            return
        pyxel.rect(0, 0, WIDTH, 17, 0)
        pyxel.text(6, 5, "PLATFORM 8", 10)
        pyxel.text(114, 5, "EXIT  %d / 8" % self.floor, 7)
        pyxel.text(245, 5, "R RESET", 6)
        pyxel.line(0, 17, WIDTH - 1, 17, 5)
        pyxel.pset(159, 120, 7)
        pyxel.pset(160, 120, 7)
        pyxel.rect(0, 225, WIDTH, 15, 0)
        pyxel.text(5, 230, "WASD MOVE  Q/E LOOK  TAB PAUSE", 6)
        if self.flash > 0:
            pyxel.rect(84, 31, 152, 15, 0)
            pyxel.text(95, 36, self.message, self.flash_color)
        if self.mode == "pause":
            pyxel.rect(92, 91, 136, 48, 0)
            pyxel.rectb(92, 91, 136, 48, 6)
            pyxel.text(108, 102, "PAUSED", 10)
            pyxel.text(108, 119, "TAB RESUME  R RESET", 7)


if __name__ == "__main__":
    game = Game()
    pyxel.run(game.update, game.draw)
