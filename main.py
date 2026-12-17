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
from gestures import read_steering, read_paddles
from keys import Keys

MODEL = Path(__file__).with_name("hand_landmarker.task")
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
             "hand_landmarker/float16/1/hand_landmarker.task")
TITLE = "Air Steering"
COLORS = {"DRIVE": (0, 220, 0), "BRAKE": (0, 0, 255), None: (160, 160, 160)}
F8 = 0x77

# Global Mode Selector state ("STEERING" or "PADDLES")
current_mode = "STEERING"


def mouse_callback(event, x, y, flags, param):
    global current_mode
    if event == cv2.EVENT_LBUTTONDOWN:
        # Clickable mode buttons at the top of the window
        if 30 <= x <= 180 and 15 <= y <= 55:
            current_mode = "STEERING"
        elif 200 <= x <= 350 and 15 <= y <= 55:
            current_mode = "PADDLES"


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


def draw_wheel(frame, left, right, color, angle=0.0):
    cx, cy = (left[0] + right[0]) // 2, (left[1] + right[1]) // 2
    radius = int(math.dist(left, right) / 2)
    if radius < 10:
        return

    # Advanced Sci-Fi HUD Outer & Inner Rings
    cv2.circle(frame, (cx, cy), radius, color, 6, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), max(radius - 12, 5), (100, 100, 100), 2, cv2.LINE_AA)

    # Geometric Steering Yoke Spokes
    bottom = (int(cx - (right[1] - left[1]) * 0.5), int(cy + (right[0] - left[0]) * 0.5))
    for end in (left, right, bottom):
        cv2.line(frame, (cx, cy), end, color, 4, cv2.LINE_AA)
        cv2.line(frame, (cx, cy), end, (255, 255, 255), 1, cv2.LINE_AA)

    # Rotating Center Cockpit HUD Reticle
    rad = math.radians(angle)
    reticle_size = 18
    p1 = (int(cx + reticle_size * math.cos(rad)), int(cy + reticle_size * math.sin(rad)))
    p2 = (int(cx - reticle_size * math.cos(rad)), int(cy - reticle_size * math.sin(rad)))
    cv2.line(frame, p1, p2, (0, 255, 255), 2, cv2.LINE_AA)
    cv2.circle(frame, (cx, cy), 8, color, 2, cv2.LINE_AA)

    # Hand Grip Target Brackets
    for pt in (left, right):
        cv2.circle(frame, pt, 12, (255, 255, 255), 2, cv2.LINE_AA)
        cv2.circle(frame, pt, 4, color, -1, cv2.LINE_AA)


def draw_ui(frame, mode, active):
    # Steering Mode Button
    s_color = (0, 200, 0) if mode == "STEERING" else (70, 70, 70)
    cv2.rectangle(frame, (30, 15), (180, 55), s_color, -1)
    cv2.putText(frame, "STEERING", (42, 42), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

    # Paddles Mode Button
    p_color = (0, 200, 0) if mode == "PADDLES" else (70, 70, 70)
    cv2.rectangle(frame, (200, 15), (350, 55), p_color, -1)
    cv2.putText(frame, "PADDLES", (225, 42), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)


def main():
    detector = load_detector()
    camera = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
    if not camera.isOpened():
        raise SystemExit("Camera nahi khula. config.py mein CAMERA_INDEX badlo.")

    cv2.namedWindow(TITLE)
    cv2.setMouseCallback(TITLE, mouse_callback)

    keys = Keys()
    active = True  # Default to ON state immediately
    f8_was = False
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
            
            result = detector.detect_for_video(image, stamp)

            f8 = bool(ctypes.windll.user32.GetAsyncKeyState(F8) & 0x8000)
            if f8 and not f8_was:
                active = not active
            f8_was = f8

            if current_mode == "STEERING":
                wheel = read_steering(result, width, height)
                if wheel and wheel[3]:
                    angle = wheel[2] if mode is None else 0.4 * angle + 0.6 * wheel[2]
                    mode, last_seen = wheel[3], now
                elif now - last_seen > config.GRACE_SECONDS:
                    mode = None

                keys.drive(mode if active else None, angle)

                if wheel:
                    draw_wheel(frame, wheel[0], wheel[1], COLORS[mode], wheel[2])
                status_text = f"{'ON' if active else 'PAUSED (F8)'} [STEERING] | {mode or 'NO INPUT'} | {angle:+.0f}"
            else:
                paddles_data = read_paddles(result, width, height)
                action = paddles_data[2] if paddles_data else None
                if action:
                    last_seen = now
                elif now - last_seen > config.GRACE_SECONDS:
                    action = None

                keys.paddles(action if active else None)

                if paddles_data:
                    l_pt, r_pt, act = paddles_data
                    cv2.circle(frame, l_pt, 22, (255, 0, 255), 3, cv2.LINE_AA)
                    cv2.circle(frame, r_pt, 22, (255, 0, 255), 3, cv2.LINE_AA)
                    cv2.line(frame, l_pt, r_pt, (255, 0, 255), 2, cv2.LINE_AA)
                status_text = f"{'ON' if active else 'PAUSED (F8)'} [PADDLES] | ACTION: {action or 'NO INPUT'}"

            draw_ui(frame, current_mode, active)
            cv2.putText(frame, status_text, (10, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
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
