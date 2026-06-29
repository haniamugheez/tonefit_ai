"""
One-time catalog importer: dress CSVs  ->  S3 + MySQL products table.

Run this on the machine that holds the dress images (e.g. the Windows box with
D:\\Tonefit_Project\\...). For every CSV row it:

  1. Loads the local product image.
  2. Generates a transparent garment cutout (white background removed) for AR.
  3. Uploads BOTH the original and the cutout to S3.
  4. Upserts a row into the `products` table, including the pre-detected
     primary_color / color_hex so recommendations can colour-match.

It is idempotent: re-running updates existing rows (keyed by a stable
content hash) instead of creating duplicates.

Usage (from project root, with .env providing DB + AWS_* credentials):
    python -m scripts.import_catalog \
        party_wear_database.csv summer_wear_database.csv winter_wear_database.csv \
        shadi_wear_database.csv

Notes:
  - The products table is extended with primary_color / color_hex columns
    (additive; existing API responses are unaffected since they select fixed
    fields).
  - Images are stored under S3 keys:  catalog/<category>/<id>_<name>
    and cutouts under:                catalog_cutouts/<category>/<id>_<name>.png
"""

import os
import sys
import csv
import hashlib

import cv2
import numpy as np

from dotenv import load_dotenv

load_dotenv()

from sqlalchemy import text
from app.db.session import SessionLocal, engine
from app.utils.s3 import s3_client, BUCKET_NAME

# Reuse the exact cutout logic the AR pipeline uses, so the catalog cutouts
# match what the try-on expects.
from app.api.tryon import garment_cutout


def ensure_color_columns():
    """Add primary_color / color_hex columns to `products` if they are absent."""
    with engine.begin() as conn:
        for col in ("primary_color VARCHAR(50)", "color_hex VARCHAR(10)"):
            name = col.split()[0]
            try:
                conn.execute(text(f"ALTER TABLE products ADD COLUMN {col}"))
                print(f"  + added column products.{name}")
            except Exception:
                # Column already exists (or DB rejects duplicate) — safe to skip.
                pass


def stable_id(row):
    """Deterministic id from image name so re-imports update, not duplicate."""
    key = f"{row.get('main_category','')}/{row.get('image_name','')}"
    return int(hashlib.sha1(key.encode()).hexdigest()[:8], 16)


def s3_upload_bytes(data: bytes, key: str, content_type: str) -> str:
    s3_client.put_object(
        Bucket=BUCKET_NAME, Key=key, Body=data, ContentType=content_type
    )
    return f"https://{BUCKET_NAME}.s3.amazonaws.com/{key}"


def process_row(db, row):
    """Import a single CSV row. Returns True on success."""
    local_path = row.get("image_path", "").strip()
    if not local_path or not os.path.exists(local_path):
        print(f"  skip (image missing): {local_path}")
        return False

    img = cv2.imread(local_path)
    if img is None:
        print(f"  skip (unreadable): {local_path}")
        return False

    pid = stable_id(row)
    category = (row.get("main_category") or "misc").replace(" ", "_")
    base_name = row.get("image_name", f"{pid}.jpg")

    # 1. Original image
    ok, orig_buf = cv2.imencode(".jpg", img)
    orig_key = f"catalog/{category}/{pid}_{base_name}"
    orig_url = s3_upload_bytes(orig_buf.tobytes(), orig_key, "image/jpeg")

    # 2. Transparent garment cutout for AR overlay
    rgba = garment_cutout(img)
    ok, cut_buf = cv2.imencode(".png", rgba)
    cutout_key = f"catalog_cutouts/{category}/{pid}_{base_name}.png"
    s3_upload_bytes(cut_buf.tobytes(), cutout_key, "image/png")

    # 3. Upsert product row
    db.execute(
        text("""
        INSERT INTO products
            (id, name, image_url, sub_category, main_category, brand_name, price,
             primary_color, color_hex)
        VALUES
            (:id, :name, :image_url, :sub_category, :main_category, :brand_name, :price,
             :primary_color, :color_hex)
        ON DUPLICATE KEY UPDATE
            name=VALUES(name), image_url=VALUES(image_url),
            sub_category=VALUES(sub_category), main_category=VALUES(main_category),
            brand_name=VALUES(brand_name), price=VALUES(price),
            primary_color=VALUES(primary_color), color_hex=VALUES(color_hex)
    """),
        {
            "id": pid,
            "name": row.get("image_name", "Dress"),
            "image_url": orig_url,
            "sub_category": row.get("sub_category"),
            "main_category": row.get("main_category"),
            "brand_name": row.get("brand_name"),
            "price": row.get("price", "0"),
            "primary_color": row.get("primary_color"),
            "color_hex": row.get("color_hex"),
        },
    )
    return True


def main(csv_files):
    if not csv_files:
        print("Provide one or more CSV files. See module docstring.")
        return

    print("Ensuring catalog colour columns exist...")
    ensure_color_columns()

    db = SessionLocal()
    total, ok = 0, 0
    try:
        for path in csv_files:
            if not os.path.exists(path):
                print(f"CSV not found: {path}")
                continue
            print(f"\nImporting {path} ...")
            with open(path, newline="", encoding="utf-8") as f:
                for i, row in enumerate(csv.DictReader(f), start=1):
                    total += 1
                    if process_row(db, row):
                        ok += 1
                    if i % 50 == 0:
                        db.commit()
                        print(f"  ...{i} rows")
            db.commit()
        print(f"\nDone. Imported/updated {ok}/{total} products.")
    finally:
        db.close()


if __name__ == "__main__":
    main(sys.argv[1:])
