"""
Train the Random Forest skin-tone classifier (Fair / Medium / Deep).

Run from the PROJECT ROOT:
    python -m Skintone_analysis_recommendation.train_skin_tone

No labeled photo dataset ships with this repo, so this script bootstraps a
realistic training set by sampling skin colors across the tone spectrum (in
BGR), then extracting the SAME [L, a, b, H, S, V] features used at inference
time (see ml_skin_tone.extract_features). The result is a genuine, serialized
RandomForest model saved to models/skin_tone_rf.joblib.

When you collect real labeled selfies, replace generate_dataset() with a loader
that reads your images + labels and calls extract_features() on each — the rest
of the pipeline stays the same.
"""

import os
import numpy as np
import cv2
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import joblib

from Skintone_analysis_recommendation.ml_skin_tone import (
    extract_features,
    MODEL_PATH,
    TONE_CLASSES,
)

RANDOM_STATE = 42
SAMPLES_PER_CLASS = 800

# Representative skin-color ranges per tone, expressed as BGR (low, high).
# These overlap slightly on purpose so the classifier learns real boundaries
# instead of hard thresholds.
_BGR_RANGES = {
    "Fair":   (np.array([180, 200, 230]), np.array([220, 235, 255])),
    "Medium": (np.array([120, 150, 190]), np.array([160, 188, 222])),
    "Deep":   (np.array([55,  75,  110]), np.array([100, 120, 155])),
}


def generate_dataset(rng):
    """Build (X, y) by sampling skin colors and extracting inference features."""
    X, y = [], []
    for tone, (low, high) in _BGR_RANGES.items():
        for _ in range(SAMPLES_PER_CLASS):
            color = np.array(
                [rng.integers(low[i], high[i] + 1) for i in range(3)],
                dtype=np.uint8,
            )
            # A uniform 16x16 patch of this skin color.
            patch = np.full((16, 16, 3), color, dtype=np.uint8)
            features, _ = extract_features(patch, use_mask=False)
            X.append(features)
            y.append(tone)
    return np.array(X, dtype=float), np.array(y)


def main():
    rng = np.random.default_rng(RANDOM_STATE)
    X, y = generate_dataset(rng)
    print(f"Generated {len(X)} samples across classes: {TONE_CLASSES}")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_STATE, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=None,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    print(f"\nTest accuracy: {accuracy_score(y_test, preds):.4f}\n")
    print(classification_report(y_test, preds))

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    print(f"Saved trained model -> {MODEL_PATH}")


if __name__ == "__main__":
    main()
