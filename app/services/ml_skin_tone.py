"""
Skin-tone classification using a trained Random Forest model (scikit-learn).

Replaces the old brightness-threshold heuristic with a proper ML classifier.
Features are the mean [L, a, b, H, S, V] color values of the detected skin
region (robust to lighting than raw center-pixel brightness).

If the trained model file is missing or scikit-learn / joblib are unavailable,
this module transparently falls back to the original brightness heuristic so
the API keeps working.
"""

import os
import cv2
import numpy as np

try:
    import joblib
except Exception:  # pragma: no cover - joblib ships with scikit-learn
    joblib = None

# Class labels MUST stay exactly these strings — the recommendations endpoint
# and color_guidance dict key on "Fair" / "Medium" / "Deep".
TONE_CLASSES = ["Fair", "Medium", "Deep"]

from app.core.logging import get_logger

logger = get_logger(__name__)

MODEL_PATH = os.path.join("models", "skin_tone_rf.joblib")

# HSV skin range (same values used by the try-on skin_mask).
_LOWER_SKIN = np.array([0, 20, 70], dtype=np.uint8)
_UPPER_SKIN = np.array([20, 255, 255], dtype=np.uint8)

_model_cache = {"model": None, "loaded": False}


def _skin_pixels(img_bgr, use_mask=True):
    """Return an (N, 3) array of BGR skin pixels.

    Uses an HSV skin mask; if too few skin pixels are found, falls back to the
    center region of the image (same ROI the old heuristic used).
    """
    h, w = img_bgr.shape[:2]
    if use_mask:
        hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(hsv, _LOWER_SKIN, _UPPER_SKIN)
        pixels = img_bgr[mask > 0]
        if pixels.shape[0] >= 50:
            return pixels
    roi = img_bgr[h // 3:2 * h // 3, w // 3:2 * w // 3]
    return roi.reshape(-1, 3)


def extract_features(img_bgr, use_mask=True):
    """Extract the 6-D feature vector and the mean BGR skin color.

    Feature vector (order matters — training and inference MUST match):
        [mean_L, mean_a, mean_b, mean_H, mean_S, mean_V]

    Returns: (features: np.ndarray shape (6,), mean_bgr: np.ndarray shape (3,))
    """
    pixels = _skin_pixels(img_bgr, use_mask=use_mask).astype(np.uint8).reshape(-1, 1, 3)
    lab = cv2.cvtColor(pixels, cv2.COLOR_BGR2LAB).reshape(-1, 3)
    hsv = cv2.cvtColor(pixels, cv2.COLOR_BGR2HSV).reshape(-1, 3)

    mean_lab = lab.mean(axis=0)
    mean_hsv = hsv.mean(axis=0)
    mean_bgr = pixels.reshape(-1, 3).mean(axis=0)

    features = np.array(
        [mean_lab[0], mean_lab[1], mean_lab[2],
         mean_hsv[0], mean_hsv[1], mean_hsv[2]],
        dtype=float,
    )
    return features, mean_bgr


def _bgr_to_hex(bgr):
    return "#%02x%02x%02x" % (int(bgr[2]), int(bgr[1]), int(bgr[0]))


def _heuristic_tone(mean_bgr):
    """Original brightness-threshold heuristic, used as a fallback."""
    brightness = float(np.sum(mean_bgr)) / 3.0
    if brightness > 180:
        return "Fair"
    elif brightness > 120:
        return "Medium"
    return "Deep"


def load_model():
    """Load and cache the trained Random Forest model (or None if unavailable)."""
    if _model_cache["loaded"]:
        return _model_cache["model"]
    _model_cache["loaded"] = True

    if joblib is not None and os.path.exists(MODEL_PATH):
        try:
            _model_cache["model"] = joblib.load(MODEL_PATH)
            logger.info("Loaded skin-tone Random Forest model from %s", MODEL_PATH)
        except Exception as e:
            logger.warning("Failed to load skin-tone model (%s); using heuristic.", e)
            _model_cache["model"] = None
    else:
        logger.warning("Skin-tone model not found at %s; using heuristic.", MODEL_PATH)
    return _model_cache["model"]


def predict_skin_tone(img_bgr):
    """Classify skin tone for a BGR image.

    Returns (tone_name, hex_code). Uses the Random Forest model when available,
    otherwise the brightness heuristic. hex_code is always the mean skin color.
    """
    features, mean_bgr = extract_features(img_bgr, use_mask=True)
    hex_code = _bgr_to_hex(mean_bgr)

    model = load_model()
    if model is not None:
        try:
            tone = str(model.predict([features])[0])
            return tone, hex_code
        except Exception as e:
            logger.warning("Skin-tone prediction failed (%s); using heuristic.", e)

    return _heuristic_tone(mean_bgr), hex_code
