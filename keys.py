import ctypes
import config

# Win32 Virtual Key Mapping for direct, reliable key injection in PowerShell without admin
VK_MAP = {
    "a": 0x41, "d": 0x44, "w": 0x57, "s": 0x53,
    "left": 0x25, "right": 0x27, "up": 0x26, "down": 0x28,
    "space": 0x20
}


class Keys:
    def __init__(self):
        self.down = set()
        self.pulse = 0.0

    def _send_key(self, key, press=True):
        vk = VK_MAP.get(str(key).lower(), 0)
        if vk:
            flags = 0x0002 if not press else 0x0000  # 0x0002 is KEYEVENTF_KEYUP
            ctypes.windll.user32.keybd_event(vk, 0, flags, 0)

    def hold(self, wanted):
        for key in self.down - wanted:
            self._send_key(key, press=False)
        for key in wanted - self.down:
            self._send_key(key, press=True)
        self.down = set(wanted)

    def drive(self, mode, angle):
        wanted = set()
        if mode == "BRAKE":
            wanted.add(config.KEY_BRAKE)
        elif mode == "DRIVE" and config.AUTO_ACCELERATE:
            wanted.add(config.KEY_ACCEL)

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
