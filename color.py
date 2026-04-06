"""Color correction functions for webcam frames.

All functions take a BGR uint8 numpy array and return a corrected BGR uint8 array.
"""

import cv2
import numpy as np


def apply_brightness_contrast(frame, brightness=0, contrast=1.0):
    """Adjust brightness (additive) and contrast (multiplicative)."""
    return cv2.convertScaleAbs(frame, alpha=contrast, beta=brightness)


def apply_gamma(frame, gamma=1.0):
    """Apply gamma correction using a lookup table."""
    if gamma == 1.0:
        return frame
    inv_gamma = 1.0 / max(gamma, 0.01)
    table = np.array(
        [(i / 255.0) ** inv_gamma * 255 for i in range(256)], dtype=np.uint8
    )
    return cv2.LUT(frame, table)


def apply_saturation(frame, saturation=1.0):
    """Scale the saturation channel in HSV space."""
    if saturation == 1.0:
        return frame
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] *= saturation
    hsv[:, :, 1] = np.clip(hsv[:, :, 1], 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)


def apply_hue_shift(frame, hue_shift=0):
    """Shift the hue channel. OpenCV hue range is 0-179."""
    if hue_shift == 0:
        return frame
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    hsv[:, :, 0] = ((hsv[:, :, 0].astype(np.int16) + hue_shift) % 180).astype(
        np.uint8
    )
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def apply_white_balance(frame, temperature=6500):
    """Simplified white balance based on color temperature (2000K-10000K)."""
    if temperature == 6500:
        return frame

    # Normalize temperature offset from neutral (6500K)
    offset = (temperature - 6500) / 4500.0  # range roughly -1.0 to +1.0

    result = frame.astype(np.float32)
    # BGR channel order
    if offset < 0:
        # Warmer: boost red, reduce blue
        result[:, :, 2] *= 1.0 + abs(offset) * 0.4  # R up
        result[:, :, 0] *= 1.0 - abs(offset) * 0.4  # B down
    else:
        # Cooler: boost blue, reduce red
        result[:, :, 0] *= 1.0 + offset * 0.4  # B up
        result[:, :, 2] *= 1.0 - offset * 0.4  # R down

    return np.clip(result, 0, 255).astype(np.uint8)


def apply_rgb_gains(frame, r_gain=1.0, g_gain=1.0, b_gain=1.0):
    """Apply per-channel gain multipliers (BGR order in OpenCV)."""
    if r_gain == 1.0 and g_gain == 1.0 and b_gain == 1.0:
        return frame
    result = frame.astype(np.float32)
    result[:, :, 0] *= b_gain
    result[:, :, 1] *= g_gain
    result[:, :, 2] *= r_gain
    return np.clip(result, 0, 255).astype(np.uint8)


def apply_all(frame, settings):
    """Apply the full correction pipeline in the correct order.

    Order: white balance -> RGB gains -> brightness/contrast -> gamma -> saturation -> hue
    """
    frame = apply_white_balance(frame, settings.get("white_balance", 6500))
    frame = apply_rgb_gains(
        frame,
        settings.get("r_gain", 1.0),
        settings.get("g_gain", 1.0),
        settings.get("b_gain", 1.0),
    )
    frame = apply_brightness_contrast(
        frame, settings.get("brightness", 0), settings.get("contrast", 1.0)
    )
    frame = apply_gamma(frame, settings.get("gamma", 1.0))
    frame = apply_saturation(frame, settings.get("saturation", 1.0))
    frame = apply_hue_shift(frame, settings.get("hue_shift", 0))
    return frame
