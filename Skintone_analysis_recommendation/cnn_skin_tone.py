"""
CNN skin-tone inference (TFLite) with response-preserving label mapping.

This wraps the trained MobileNetV2 classifier (converted to TFLite by
scripts/convert_h5_to_tflite.py). The CNN was trained on classes
``dark / fair / light``; the public API has always returned ``Fair / Medium /
Deep``. To avoid changing any API response, CNN outputs are mapped:

    fair  -> "Fair"
    light -> "Medium"
    dark  -> "Deep"

`classify_skin_tone` prefers the CNN when its TFLite model is present and falls
back to the existing Random-Forest / heuristic path otherwise, so behaviour
degrades gracefully and the response vocabulary never changes.
"""

import os
import cv2
import numpy as np

from Skintone_analysis_recommendation.ml_skin_tone import (
    extract_features,
    _bgr_to_hex,
    predict_skin_tone,
)

# Try a lightweight tflite runtime first; fall back to full TensorFlow's bundled
# interpreter. If neither is installed, the CNN path is simply skipped.
try:
    from tflite_runtime.interpreter import Interpreter  # type: ignore
except Exception:
    try:
        from tensorflow.lite import Interpreter  # type: ignore
    except Exception:
        Interpreter = None

from core.logging import get_logger

logger = get_logger(__name__)

MODEL_PATH = os.path.join("models", "skin_tone_cnn.tflite")
IMG_SIZE = (224, 224)

# CNN training class order (must match skintone_classes.json).
CNN_CLASSES = ["dark", "fair", "light"]

# Map CNN labels onto the frozen public API vocabulary.
CNN_TO_API = {"fair": "Fair", "light": "Medium", "dark": "Deep"}

_cache = {"interp": None, "loaded": False}


def _load():
    """Load and cache the TFLite interpreter (or None if unavailable)."""
    if _cache["loaded"]:
        return _cache["interp"]
    _cache["loaded"] = True

    if Interpreter is not None and os.path.exists(MODEL_PATH):
        try:
            interp = Interpreter(model_path=MODEL_PATH)
            interp.allocate_tensors()
            _cache["interp"] = interp
            logger.info("Loaded skin-tone CNN (TFLite) from %s", MODEL_PATH)
        except Exception as e:
            logger.warning("Failed to load CNN model (%s); using fallback.", e)
    else:
        logger.warning("CNN model not found at %s; using fallback.", MODEL_PATH)
    return _cache["interp"]


def _predict_cnn(img_bgr):
    """Run the TFLite CNN. Returns an API tone label, or None on any failure."""
    interp = _load()
    if interp is None:
        return None
    try:
        rgb = cv2.cvtColor(cv2.resize(img_bgr, IMG_SIZE), cv2.COLOR_BGR2RGB)
        # The model contains an internal Rescaling layer, so it expects raw
        # 0-255 float input (matching training).
        x = rgb.astype(np.float32)[None, ...]
        inp = interp.get_input_details()[0]
        out = interp.get_output_details()[0]
        interp.set_tensor(inp["index"], x)
        interp.invoke()
        probs = interp.get_tensor(out["index"])[0]
        cnn_label = CNN_CLASSES[int(np.argmax(probs))]
        return CNN_TO_API.get(cnn_label)
    except Exception as e:
        logger.warning("CNN prediction failed (%s); using fallback.", e)
        return None


def classify_skin_tone(img_bgr):
    """Return (tone, hex_code) using the CNN when available, else the fallback.

    tone is always one of the existing API labels: "Fair" / "Medium" / "Deep".
    """
    tone = _predict_cnn(img_bgr)
    if tone is not None:
        # hex_code is the mean skin colour, consistent with the fallback path.
        _, mean_bgr = extract_features(img_bgr, use_mask=True)
        return tone, _bgr_to_hex(mean_bgr)

    # Fall back to the Random-Forest / brightness path (also returns API labels).
    return predict_skin_tone(img_bgr)
