"""
Backend smoke test for the AR/recommendation pipeline.

Run locally (in the app's virtualenv, where cv2/sklearn/tflite are installed)
to verify the moving parts before wiring the mobile app. Does NOT touch the
database or AWS — it exercises the ML + ranking logic only.

    python -m scripts.smoke_test

Checks:
  1. recommendation_engine ranks tone-flattering colours first (pure logic).
  2. ml_skin_tone classifies a synthetic image (RF or heuristic fallback).
  3. cnn_skin_tone reports whether the trained TFLite model is loaded, and
     classifies the same image (always returns Fair/Medium/Deep).
"""

import numpy as np


def check_ranking():
    from Skintone_analysis_recommendation.recommendation_engine import rank_products
    prods = [
        {"id": 1, "primary_color": "Gray"},
        {"id": 2, "primary_color": "Navy"},
        {"id": 3, "primary_color": "Pink"},
    ]
    ranked = [p["id"] for p in rank_products(prods, "Fair")]
    ok = ranked[0] == 2 and sorted(ranked) == [1, 2, 3]
    print(f"[1] ranking            : {'OK' if ok else 'FAIL'}  order={ranked}")
    return ok


def _synthetic_face(bgr=(150, 170, 200)):
    """A solid skin-coloured image so the classifiers have something to read."""
    img = np.zeros((256, 256, 3), dtype=np.uint8)
    img[:] = np.array(bgr, dtype=np.uint8)
    return img


def check_ml_skin_tone():
    from Skintone_analysis_recommendation.ml_skin_tone import predict_skin_tone
    tone, hexc = predict_skin_tone(_synthetic_face())
    ok = tone in ("Fair", "Medium", "Deep") and isinstance(hexc, str)
    print(f"[2] ml_skin_tone (RF)  : {'OK' if ok else 'FAIL'}  tone={tone} hex={hexc}")
    return ok


def check_cnn():
    import os
    from Skintone_analysis_recommendation import cnn_skin_tone
    present = os.path.exists(cnn_skin_tone.MODEL_PATH)
    tone, hexc = cnn_skin_tone.classify_skin_tone(_synthetic_face())
    ok = tone in ("Fair", "Medium", "Deep")
    src = "CNN" if present else "fallback (no .tflite yet)"
    print(f"[3] cnn_skin_tone      : {'OK' if ok else 'FAIL'}  via {src}  tone={tone}")
    return ok


def main():
    print("ToneFit backend smoke test")
    print("-" * 40)
    results = [check_ranking(), check_ml_skin_tone(), check_cnn()]
    print("-" * 40)
    print("RESULT:", "ALL PASS" if all(results) else "SOME FAILED")


if __name__ == "__main__":
    main()
