import sys

sys.dont_write_bytecode = True  # __pycache__ folder na bane

import ctypes
import math
import time
import urllib.request
from pathlib import Path

import cv2
import mediapipe as mp

import config
from gestures import read_wheel
from keys import Keys

MODEL = Path(__file__).with_name("hand_landmarker.task")
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
             "hand_landmarker/float16/1/hand_landmarker.task")
TITLE = "Air Steering"
COLORS = {"DRIVE": (0, 220, 0), "BRAKE": (0, 0, 255), None: (160, 160, 160)}
F8 = 0x77


def load_detector():
    if not MODEL.exists():
        print("Hand model download ho raha hai...")
        part = MODEL.with_suffix(".part")
        urllib.request.urlretrieve(MODEL_URL, part)
        part.replace(MODEL)
    vision = mp.tasks.vision
    options = vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=MODEL.read_bytes()),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=2,
        min_hand_detection_confidence=0.3,
        min_hand_presence_confidence=0.3,
        min_tracking_confidence=0.3,
    )
    return vision.HandLandmarker.create_from_options(options)


def draw_wheel(frame, left, right, color):
    cx, cy = (left[0] + right[0]) // 2, (left[1] + right[1]) // 2
    bottom = (cx - (right[1] - left[1]) // 2, cy + (right[0] - left[0]) // 2)
    cv2.circle(frame, (cx, cy), int(math.dist(left, right) / 2), color, 8)
    for end in (left, right, bottom):
        cv2.line(frame, (cx, cy), end, color, 5)


def main():
    detector = load_detector()
    camera = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
    if not camera.isOpened():
        raise SystemExit("Camera nahi khula. config.py mein CAMERA_INDEX badlo.")

    keys = Keys()
    active = f8_was = False
    mode, angle, last_seen, stamp = None, 0.0, 0.0, 0
    start = time.monotonic()
    try:
        while True:
            ok, frame = camera.read()
            if not ok:
                break
            frame = cv2.flip(frame, 1)
            height, width = frame.shape[:2]
            now = time.monotonic()
            stamp = max(stamp + 1, int((now - start) * 1000))
            image = mp.Image(image_format=mp.ImageFormat.SRGB,
                             data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            wheel = read_wheel(detector.detect_for_video(image, stamp), width, height)

            if wheel and wheel[3]:
                angle = wheel[2] if mode is None else 0.4 * angle + 0.6 * wheel[2]
                mode, last_seen = wheel[3], now
            elif now - last_seen > config.GRACE_SECONDS:
                mode = None

            f8 = bool(ctypes.windll.user32.GetAsyncKeyState(F8) & 0x8000)
            if f8 and not f8_was:
                active = not active
            f8_was = f8
            keys.drive(mode if active else None, angle)

            if wheel:
                draw_wheel(frame, wheel[0], wheel[1], COLORS[mode])
            text = f"{'ON' if active else 'PAUSED (F8)'} | {mode or 'NO INPUT'} | {angle:+.0f}"
            cv2.putText(frame, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, COLORS[mode], 2)
            cv2.imshow(TITLE, cv2.resize(frame, None, fx=1.0, fy=1.0))
            cv2.setWindowProperty(TITLE, cv2.WND_PROP_TOPMOST, 1)
            if cv2.waitKey(1) & 0xFF == ord("q") or cv2.getWindowProperty(TITLE, cv2.WND_PROP_VISIBLE) < 1:
                break
    finally:
        keys.hold(set())
        camera.release()
        cv2.destroyAllWindows()
        detector.close()


if __name__ == "__main__":
    main()
