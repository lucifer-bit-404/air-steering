import math

FINGERS = ((8, 6), (12, 10), (16, 14), (20, 18))  # (tip, beech ka joint)


def hand_pose(points):
    """'fist' (grip), 'open' ya None"""
    def from_wrist(i):
        p, w = points[i], points[0]
        return math.hypot(p.x - w.x, p.y - w.y)

    raised = sum(from_wrist(tip) > from_wrist(joint) * 1.08 for tip, joint in FINGERS)
    if raised <= 3:
        return "fist"
    if raised >= 4:
        return "open"
    return None


def read_steering(result, width, height):
    """(left, right, angle, mode), ya None agar dono haath nahi dikhe"""
    if not result or not result.hand_landmarks or len(result.hand_landmarks) < 2:
        return None
    hands = sorted(result.hand_landmarks, key=lambda h: h[9].x)
    left_hand, right_hand = hands[0], hands[1]
    
    l_pt = (int(left_hand[9].x * width), int(left_hand[9].y * height))
    r_pt = (int(right_hand[9].x * width), int(right_hand[9].y * height))
    
    angle = math.degrees(math.atan2(r_pt[1] - l_pt[1], r_pt[0] - l_pt[0]))
    a = hand_pose(left_hand)
    b = hand_pose(right_hand)
    
    if a == "open" and b == "open":
        mode = "BRAKE"
    elif a == "fist" and b == "fist":
        mode = "DRIVE"
    else:
        mode = "DRIVE" if (a and b) else None
    return l_pt, r_pt, angle, mode


def read_paddles(result, width, height):
    """Returns (left_pt, right_pt, action) for Paddle mode"""
    if not result or not result.hand_landmarks or len(result.hand_landmarks) < 2:
        return None
    hands = sorted(result.hand_landmarks, key=lambda h: h[9].x)
    left_hand, right_hand = hands[0], hands[1]
    
    l_pt = (int(left_hand[9].x * width), int(left_hand[9].y * height))
    r_pt = (int(right_hand[9].x * width), int(right_hand[9].y * height))
    
    l_pose = hand_pose(left_hand)
    r_pose = hand_pose(right_hand)
    
    # Paddle rules:
    # 1. Left fist + Right open -> TURN_RIGHT (D)
    # 2. Right fist + Left open -> TURN_LEFT (A)
    # 3. Both open -> BRAKE (S)
    # 4. Both fist -> DRIVE (W)
    if l_pose == "fist" and r_pose == "open":
        action = "TURN_RIGHT"  # D
    elif r_pose == "fist" and l_pose == "open":
        action = "TURN_LEFT"   # A
    elif l_pose == "open" and r_pose == "open":
        action = "BRAKE"       # S
    elif l_pose == "fist" and r_pose == "fist":
        action = "DRIVE"       # W
    else:
        action = None
    return l_pt, r_pt, action
