"""Pure geometric feature extraction from 21 normalized hand landmarks.

All distances are normalized by palm size (wrist[0] to middle_mcp[9]) so
thresholds do not depend on how close the hand is to the camera.
"""

from __future__ import annotations

import math

from backend.models import FingerStates, GestureFeatures, LandmarkPoint

# Canonical 21-landmark indices
WRIST = 0
THUMB_CMC = 1
THUMB_MCP = 2
THUMB_IP = 3
THUMB_TIP = 4
INDEX_MCP = 5
INDEX_PIP = 6
INDEX_DIP = 7
INDEX_TIP = 8
MIDDLE_MCP = 9
MIDDLE_PIP = 10
MIDDLE_DIP = 11
MIDDLE_TIP = 12
RING_MCP = 13
RING_PIP = 14
RING_DIP = 15
RING_TIP = 16
PINKY_MCP = 17
PINKY_PIP = 18
PINKY_DIP = 19
PINKY_TIP = 20

MIN_PALM_SIZE = 1e-4

HAND_CONNECTIONS: list[tuple[int, int]] = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]


def distance_2d(a: LandmarkPoint, b: LandmarkPoint) -> float:
    """Euclidean distance between two landmarks in normalized 2D image space."""
    return math.hypot(a.x - b.x, a.y - b.y)


def _finger_extended(
    wrist: LandmarkPoint,
    mcp: LandmarkPoint,
    pip: LandmarkPoint,
    tip: LandmarkPoint,
    palm_size: float,
) -> bool:
    """Return True if a non-thumb finger is clearly extended.

    Uses both radial extension (tip further from wrist than PIP) and minimum
    tip-to-MCP reach normalized by palm size so foreshortened curls do not
    flicker open.
    """
    tip_wrist = distance_2d(tip, wrist)
    pip_wrist = distance_2d(pip, wrist)
    tip_mcp = distance_2d(tip, mcp)
    return (tip_wrist > pip_wrist * 1.12) and (tip_mcp > palm_size * 0.62)


def _thumb_extended(landmarks: list[LandmarkPoint], palm_size: float) -> bool:
    """Return True if the thumb tip is extended away from the palm core."""
    thumb_tip = landmarks[THUMB_TIP]
    thumb_ip = landmarks[THUMB_IP]
    index_mcp = landmarks[INDEX_MCP]
    pinky_mcp = landmarks[PINKY_MCP]
    # Compare thumb tip spread to pinky MCP vs thumb IP, invariant to left/right hand.
    tip_to_pinky = distance_2d(thumb_tip, pinky_mcp)
    ip_to_pinky = distance_2d(thumb_ip, pinky_mcp)
    tip_to_index_mcp = distance_2d(thumb_tip, index_mcp)
    return (tip_to_pinky > ip_to_pinky * 1.08) and (tip_to_index_mcp > palm_size * 0.42)


def compute_palm_size(landmarks: list[LandmarkPoint]) -> float:
    """Return palm reference length floored against zero division."""
    if len(landmarks) < 21:
        return MIN_PALM_SIZE
    return max(distance_2d(landmarks[WRIST], landmarks[MIDDLE_MCP]), MIN_PALM_SIZE)


def extract_features(landmarks: list[LandmarkPoint]) -> GestureFeatures:
    """Extract palm-normalized geometric features from 21 hand landmarks."""
    if len(landmarks) < 21:
        return GestureFeatures()

    wrist = landmarks[WRIST]
    palm_size = compute_palm_size(landmarks)

    pinch_dist = distance_2d(landmarks[THUMB_TIP], landmarks[INDEX_TIP])
    pinch_ratio = pinch_dist / palm_size

    palm_center_x = (
        wrist.x
        + landmarks[INDEX_MCP].x
        + landmarks[MIDDLE_MCP].x
        + landmarks[RING_MCP].x
        + landmarks[PINKY_MCP].x
    ) / 5.0
    palm_center_y = (
        wrist.y
        + landmarks[INDEX_MCP].y
        + landmarks[MIDDLE_MCP].y
        + landmarks[RING_MCP].y
        + landmarks[PINKY_MCP].y
    ) / 5.0

    fingers = FingerStates(
        thumb=_thumb_extended(landmarks, palm_size),
        index=_finger_extended(
            wrist, landmarks[INDEX_MCP], landmarks[INDEX_PIP], landmarks[INDEX_TIP], palm_size
        ),
        middle=_finger_extended(
            wrist, landmarks[MIDDLE_MCP], landmarks[MIDDLE_PIP], landmarks[MIDDLE_TIP], palm_size
        ),
        ring=_finger_extended(
            wrist, landmarks[RING_MCP], landmarks[RING_PIP], landmarks[RING_TIP], palm_size
        ),
        pinky=_finger_extended(
            wrist, landmarks[PINKY_MCP], landmarks[PINKY_PIP], landmarks[PINKY_TIP], palm_size
        ),
    )

    return GestureFeatures(
        palm_size=palm_size,
        pinch_ratio=pinch_ratio,
        palm_center_x=palm_center_x,
        palm_center_y=palm_center_y,
        index_tip_x=landmarks[INDEX_TIP].x,
        index_tip_y=landmarks[INDEX_TIP].y,
        fingers=fingers,
    )
