import ctypes
import config

# Win32 SendInput with Hardware Scan Codes for browser games (CrazyGames, WebGL, JS key events)
SendInput = ctypes.windll.user32.SendInput

# Map key names to (Virtual Key, Hardware Scan Code)
# A=0x1E, D=0x20, W=0x11, S=0x1F
KEY_INFO = {
    "a": (0x41, 0x1E),
    "d": (0x44, 0x20),
    "w": (0x57, 0x11),
    "s": (0x53, 0x1F),
    "left": (0x25, 0xCB),
    "right": (0x27, 0xCD),
    "up": (0x26, 0xC8),
    "down": (0x28, 0xD0),
    "space": (0x20, 0x39)
}


class KeyboardInput(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))
    ]


class InputUnion(ctypes.Union):
    _fields_ = [("ki", KeyboardInput)]


class Input(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_ulong),
        ("ii", InputUnion)
    ]


class Keys:
    def __init__(self):
        self.down = set()

    def _send_input(self, key_name, press=True):
        info = KEY_INFO.get(str(key_name).lower())
        if not info:
            return
        vk, scan = info
        # KEYEVENTF_SCANCODE = 0x0008, KEYEVENTF_KEYUP = 0x0002
        flags = 0x0008 if press else (0x0008 | 0x0002)

        ii = InputUnion()
        ii.ki = KeyboardInput(wVk=vk, wScan=scan, dwFlags=flags, time=0, dwExtraInfo=None)
        x = Input(type=1, ii=ii)
        SendInput(1, ctypes.byref(x), ctypes.sizeof(x))

    def hold(self, wanted):
        for key in self.down - wanted:
            self._send_input(key, press=False)
        for key in wanted - self.down:
            self._send_input(key, press=True)
        self.down = set(wanted)

    def drive(self, mode, angle):
        wanted = set()
        if mode == "BRAKE":
            wanted.add(config.KEY_BRAKE)  # S
        elif mode == "DRIVE" and config.AUTO_ACCELERATE:
            wanted.add(config.KEY_ACCEL)  # W

        if mode == "DRIVE":
            if angle < -config.DEAD_ZONE:
                wanted.add(config.KEY_LEFT)   # A
            elif angle > config.DEAD_ZONE:
                wanted.add(config.KEY_RIGHT)  # D

        self.hold(wanted)

    def paddles(self, action):
        wanted = set()
        if action == "BRAKE":
            wanted.add(config.KEY_BRAKE)  # S
        elif action == "DRIVE" and config.AUTO_ACCELERATE:
            wanted.add(config.KEY_ACCEL)  # W
        elif action == "TURN_RIGHT":
            wanted.add(config.KEY_RIGHT)  # D
        elif action == "TURN_LEFT":
            wanted.add(config.KEY_LEFT)   # A
        self.hold(wanted)
