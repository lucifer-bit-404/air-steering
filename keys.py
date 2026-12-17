import pydirectinput

import config

pydirectinput.PAUSE = 0
pydirectinput.FAILSAFE = False


class Keys:
    def __init__(self):
        self.down = set()
        self.pulse = 0.0

    def hold(self, wanted):
        for key in self.down - wanted:
            pydirectinput.keyUp(key)
        for key in wanted - self.down:
            pydirectinput.keyDown(key)
        self.down = set(wanted)

    def drive(self, mode, angle):
        wanted = set()
        if mode == "BRAKE":
            wanted.add(config.KEY_BRAKE)
        elif mode == "DRIVE" and config.AUTO_ACCELERATE:
            wanted.add(config.KEY_ACCEL)

        # Thoda ghumao = chhote taps, zyada ghumao = key dabi rahe
        strength = (abs(angle) - config.DEAD_ZONE) / (config.FULL_LOCK - config.DEAD_ZONE)
        if mode and strength > 0:
            self.pulse += min(strength, 1.0)
            if self.pulse >= 1:
                self.pulse -= 1
                wanted.add(config.KEY_RIGHT if angle > 0 else config.KEY_LEFT)
        else:
            self.pulse = 0.0
        self.hold(wanted)

    def paddles(self, action):
        wanted = set()
        if action == "BRAKE":
            wanted.add(config.KEY_BRAKE)
        elif action == "DRIVE" and config.AUTO_ACCELERATE:
            wanted.add(config.KEY_ACCEL)
        elif action == "TURN_RIGHT":
            wanted.add(config.KEY_RIGHT)  # D
        elif action == "TURN_LEFT":
            wanted.add(config.KEY_LEFT)   # A
        self.hold(wanted)
