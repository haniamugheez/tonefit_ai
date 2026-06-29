"""
Convert the trained MobileNetV2 skin-tone model (skintone_model.h5) to a small
CPU-friendly TFLite model for the backend (and, later, on-device use).

Run on the machine that has TensorFlow + the .h5 file:
    python -m scripts.convert_h5_to_tflite path/to/skintone_model.h5 \
        models/skin_tone_cnn.tflite

The resulting models/skin_tone_cnn.tflite is what cnn_skin_tone.py loads.
The class order (dark, fair, light) is preserved from training.
"""

import sys


def main(h5_path, out_path):
    import tensorflow as tf

    model = tf.keras.models.load_model(h5_path)
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    # Default (float32) keeps accuracy and stays CPU-friendly; switch to
    # optimizations=[tf.lite.Optimize.DEFAULT] for an int8 size reduction.
    tflite_model = converter.convert()

    with open(out_path, "wb") as f:
        f.write(tflite_model)
    print(f"Saved TFLite model -> {out_path} ({len(tflite_model) // 1024} KB)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python -m scripts.convert_h5_to_tflite <in.h5> <out.tflite>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
