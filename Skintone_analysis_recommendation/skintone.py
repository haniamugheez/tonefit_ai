"""Skin-Tone Analysis & Recommendation router for ToneFit AI.

This FastAPI router (prefix ``/skintone``) powers the skin-tone-driven styling
flow of the ToneFit AI backend. It exposes three authenticated endpoints:

* ``POST /analyze`` — accepts an uploaded photo, classifies the user's skin
  tone, and persists a :class:`SkinToneAnalysis` record.
* ``GET /categories`` — returns the fixed set of selectable outfit categories.
* ``GET /recommendations`` — returns curated color guidance plus catalog
  products filtered by category, with S3 presigned image URLs.

The actual skin-tone classification is delegated to ``predict_skin_tone`` in
the sibling :mod:`Skintone_analysis_recommendation.ml_skin_tone` module, a
trained scikit-learn Random Forest backed by a brightness-heuristic fallback.
"""

import os
import cv2
import numpy as np
import uuid
from fastapi import APIRouter, File, UploadFile, Depends, HTTPException
from sqlalchemy.orm import Session

from Authentication.database import get_db
from Authentication.models import SkinToneAnalysis
from Authentication.auth import get_current_user
import Authentication.models as models
from Product_Management.brand import generate_presigned_url
from Skintone_analysis_recommendation.ml_skin_tone import predict_skin_tone
from Skintone_analysis_recommendation.cnn_skin_tone import classify_skin_tone
from Skintone_analysis_recommendation.recommendation_engine import rank_products

router = APIRouter(prefix="/skintone", tags=["Skintone Analysis"])


def detect_skin_tone_logic(image_path):
    """Read an image from disk and classify its skin tone.

    Loads ``image_path`` with OpenCV and delegates classification to the ML
    model in :mod:`ml_skin_tone`. ``predict_skin_tone`` uses a trained
    scikit-learn Random Forest and automatically falls back to a brightness
    heuristic when the model is unavailable.

    Returns a ``(tone_name, hex_value)`` tuple, or ``(None, None)`` when the
    image cannot be read.
    """
    img = cv2.imread(image_path)
    if img is None:
        return None, None

    # Prefer the trained CNN (TFLite) when present; classify_skin_tone falls
    # back to the Random Forest / heuristic and always returns the existing
    # API tone vocabulary ("Fair" / "Medium" / "Deep").
    tone_name, hex_val = classify_skin_tone(img)
    return tone_name, hex_val


@router.post("/analyze")
async def analyze_skin(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Analyze an uploaded photo and persist the detected skin tone.

    Requires an authenticated user. Saves the upload under
    ``static/skin_data``, classifies the skin tone, and writes a
    :class:`SkinToneAnalysis` row tied to the current user. Returns the
    detected tone and hex value along with the next-step hint.
    """
    path_dir = "static/skin_data"
    os.makedirs(path_dir, exist_ok=True)

    file_name = f"user_{current_user.id}_{uuid.uuid4().hex}.jpg"
    file_path = os.path.join(path_dir, file_name)

    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())

    tone, hex_code = detect_skin_tone_logic(file_path)

    if not tone:
        raise HTTPException(status_code=400, detail="Could not process image")

    new_analysis = SkinToneAnalysis(
        user_id=current_user.id,
        detected_tone=tone,
        hex_code=hex_code,
        skin_image_path=file_path
    )
    db.add(new_analysis)
    db.commit()
    db.refresh(new_analysis)

    return {
        "status": "success",
        "user": current_user.first_name,
        "detected_tone": tone,
        "hex": hex_code,
        "message": "Skin tone analyze ho gaya! Ab category select karo.",
        "next_step": "GET /skintone/categories"
    }


@router.get("/categories")
async def get_categories(
    current_user: models.User = Depends(get_current_user)
):
    """Return the fixed list of selectable outfit categories.

    Requires an authenticated user. Used by the frontend to render the
    category selection buttons. Read-only; no side effects.
    """
    return {
        "status": "success",
        "categories": [
            "Party Wear",
            "Summer Wear",
            "Winter wear",
            "Shaddi wear"
        ]
    }


def detect_skin_tone_logic(image_path):
    """Read an image from disk and classify its skin tone.

    Loads ``image_path`` with OpenCV and delegates classification to the ML
    model in :mod:`ml_skin_tone`. ``predict_skin_tone`` uses a trained
    scikit-learn Random Forest and automatically falls back to a brightness
    heuristic when the model is unavailable.

    Returns a ``(tone_name, hex_value)`` tuple, or ``(None, None)`` when the
    image cannot be read.
    """
    img = cv2.imread(image_path)
    if img is None:
        return None, None

    # Prefer the trained CNN (TFLite) when present; classify_skin_tone falls
    # back to the Random Forest / heuristic and always returns the existing
    # API tone vocabulary ("Fair" / "Medium" / "Deep").
    tone_name, hex_val = classify_skin_tone(img)
    return tone_name, hex_val


@router.post("/analyze")
async def analyze_skin(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Analyze an uploaded photo and persist the detected skin tone.

    Requires an authenticated user. Saves the upload under
    ``static/skin_data``, classifies the skin tone, and writes a
    :class:`SkinToneAnalysis` row tied to the current user. Returns the
    detected tone and hex value along with the next-step hint.
    """
    path_dir = "static/skin_data"
    os.makedirs(path_dir, exist_ok=True)

    file_name = f"user_{current_user.id}_{uuid.uuid4().hex}.jpg"
    file_path = os.path.join(path_dir, file_name)

    with open(file_path, "wb") as buffer:
        buffer.write(await file.read())

    tone, hex_code = detect_skin_tone_logic(file_path)

    if not tone:
        raise HTTPException(status_code=400, detail="Could not process image")

    new_analysis = SkinToneAnalysis(
        user_id=current_user.id,
        detected_tone=tone,
        hex_code=hex_code,
        skin_image_path=file_path
    )
    db.add(new_analysis)
    db.commit()
    db.refresh(new_analysis)

    return {
        "status": "success",
        "user": current_user.first_name,
        "detected_tone": tone,
        "hex": hex_code,
        "message": "Skin tone analyze ho gaya! Ab category select karo.",
        "next_step": "GET /skintone/categories"
    }


@router.get("/categories")
async def get_categories(
    current_user: models.User = Depends(get_current_user)
):
    """Return the fixed list of selectable outfit categories.

    Requires an authenticated user. Used by the frontend to render the
    category selection buttons. Read-only; no side effects.
    """
    return {
        "status": "success",
        "categories": [
            "Party Wear",
            "Summer Wear",
            "Winter wear",
            "Shaddi wear"
        ]
    }


# Categories accepted by the recommendations endpoint; must mirror /categories.
VALID_CATEGORIES = ["Party Wear", "Summer Wear", "Winter wear", "Shaddi wear"]

@router.get("/recommendations")
async def get_clothing_recommendations(
    category: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Return color guidance and catalog products for the user's skin tone.

    Requires an authenticated user. Validates ``category`` against
    :data:`VALID_CATEGORIES`, looks up the user's most recent
    :class:`SkinToneAnalysis`, and combines tone-specific color guidance with
    products filtered by ``main_category``. Each product's image is returned as
    an S3 presigned URL. Read-only; no records are written.
    """
    if category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Valid options: {VALID_CATEGORIES}"
        )

    # Use the user's most recent analysis as the source of truth for skin tone.
    latest_analysis = db.query(models.SkinToneAnalysis).filter(
        models.SkinToneAnalysis.user_id == current_user.id
    ).order_by(models.SkinToneAnalysis.created_at.desc()).first()

    if not latest_analysis:
        raise HTTPException(
            status_code=404,
            detail="Pehle /skintone/analyze se skin tone analyze karein."
        )

    tone = latest_analysis.detected_tone

    color_guidance = {
        "Fair": {
            "hex_palette": ["#50C878", "#002366", "#E0115F", "#FFD1DC", "#3EB489"],
            "names": ["Emerald Green", "Royal Blue", "Ruby Red", "Pastel Pink", "Mint Green"],
            "advice": "Cool aur deep jewel tones aap par bohat suit karti hain."
        },
        "Medium": {
            "hex_palette": ["#FFDB58", "#008080", "#800000", "#BAB86C", "#F5F5DC"],
            "names": ["Mustard", "Teal", "Maroon", "Olive Green", "Beige"],
            "advice": "Earthy aur warm tones aapki skin ko natural glow deti hain."
        },
        "Deep": {
            "hex_palette": ["#FF8C00", "#FFFFFF", "#FF00FF", "#7851A9", "#FFF44F"],
            "names": ["Bright Orange", "White", "Magenta", "Royal Purple", "Lemon Yellow"],
            "advice": "Vibrant aur high-contrast colors aap par bohat attractive lagte hain."
        }
    }

    selected_guidance = color_guidance.get(
        tone,
        {"hex_palette": [], "names": [], "advice": ""}
    )

    products = db.query(models.Product).filter(
        models.Product.main_category == category
    ).all()

    # Order tone-flattering colours first based on the detected skin tone, so
    # the recommendations are actually driven by skin tone (not just category).
    products = rank_products(products, tone)

    # Resolve each product image to a short-lived S3 presigned URL.
    products_list = [
        {
            "id":           p.id,
            "name":         p.name,
            "price":        p.price,
            "brand_name":   p.brand_name,
            "main_category": p.main_category,
            "image_url":    generate_presigned_url(p.image_url),
        }
        for p in products
    ]

    return {
        "status": "success",
        "user_profile": {
            "name":          current_user.first_name,
            "detected_tone": tone,
            "detected_hex":  latest_analysis.hex_code
        },
        "style_guide": {
            "suggested_colors": selected_guidance["names"],
            "hex_codes":        selected_guidance["hex_palette"],
            "expert_advice":    selected_guidance["advice"]
        },
        "selected_category":  category,
        "total_products":     len(products_list),
        "recommended_outfits": products_list
    }
