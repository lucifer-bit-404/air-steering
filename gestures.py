import math

FINGERS = ((8, 6), (12, 10), (16, 14), (20, 18))  # (tip, beech ka joint)


def hand_pose(points):
    """'fist', 'open' ya None"""
    def from_wrist(i):
        p, w = points[i], points[0]
        return math.dist((p.x, p.y, p.z), (w.x, w.y, w.z))

    raised = sum(from_wrist(tip) > from_wrist(joint) * 1.15 for tip, joint in FINGERS)
    if raised <= 1:
        return "fist"
    if raised >= 3:
        return "open"
    return None


def read_wheel(result, width, height):
    """(left, right, angle, mode), ya None agar dono haath nahi dikhe"""
    if len(result.hand_landmarks) < 2:
        return None
    left, right = sorted(
        (int(h[9].x * width), int(h[9].y * height)) for h in result.hand_landmarks
    )
    angle = math.degrees(math.atan2(right[1] - left[1], right[0] - left[0]))
    a, b = (hand_pose(h) for h in result.hand_world_landmarks)
    mode = {"fist": "DRIVE", "open": "BRAKE"}.get(a) if a == b else None
    return left, right, angle, mode
