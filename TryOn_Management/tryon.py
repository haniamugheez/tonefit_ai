import os
import sys
# sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from datetime import datetime
import numpy as np
import cv2
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from Authentication.database import get_db
from Authentication.auth import get_current_user
from Authentication import models

# 1. Path register ho gaya


# 2. Correct import from file
# from AR_tryon import (
#     ensure_pose_model, garment_cutout, bake_shading, _PointSmoother,
#     _build_controls, _sample_controls, assemble_layer, match_lighting,
#     skin_mask, apply_occlusion, draw_contact_shadow, composite_over, POSE_PATH
# )

import mediapipe as mp  # type: ignore
from mediapipe.tasks import python as mp_python  # type: ignore
from mediapipe.tasks.python import vision as mp_vision  # type: ignore

router = APIRouter(prefix="/tryon", tags=["TryOn"])

UPLOAD_DIR = "static/tryon_data"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/capture")
async def save_tryon_image(
    product_id: int,
    image_file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # 1. Database se product/dress fetch karein
    product_query = text("SELECT image_url, name FROM products WHERE id = :p_id LIMIT 1")
    product_row = db.execute(product_query, {"p_id": product_id}).fetchone()
    
    if not product_row:
        return {
            "status": "failed",
            "error_type": "product_not_found",
            "message": "Product/Dress not found in database",
            "data": None
        }
    
    dress_url = product_row.image_url  

    # 2. Uploaded snapshot ko image frame mein convert karein
    try:
        file_bytes = await image_file.read()
        nparr = np.frombuffer(file_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError()
    except Exception:
        return {
            "status": "failed",
            "error_type": "invalid_file",
            "message": "Invalid image file format uploaded. Please upload a proper photo.",
            "data": None
        }

    H, W = frame.shape[:2]

    # 3. MediaPipe Pose Initializer Setup
    ensure_pose_model()
    pose = mp_vision.PoseLandmarker.create_from_options(
        mp_vision.PoseLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=POSE_PATH),
            running_mode=mp_vision.RunningMode.IMAGE,
            output_segmentation_masks=True
        )
    )

    mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    res = pose.detect(mp_img)

    # 4. Pose detection validations checking (No exceptions thrown, custom messages instead)
    if not res.pose_landmarks:
        return {
            "status": "failed",
            "error_type": "no_human_detected",
            "message": "no human detect it! Please stand infront of camera.",
            "data": None
        }

    lm = res.pose_landmarks[0]
    MIN_VIS = 0.5
    need = [lm[11], lm[12], lm[23], lm[24]]  # Shoulder aur Hips landmarks
    
    # Check ke kya body bohot zyada dur hai ya visibility kharab hai?
    if not all((getattr(p, "visibility", 1.0) >= MIN_VIS) for p in need):
        return {
            "status": "failed",
            "error_type": "low_visibility",
            "message": "You're too far, please come closer.",
            "data": None
        }

    # 5. Core AR Realism Pipeline (Sirf tab chalega jab upar wale checks clear hon)
    dress_img = cv2.imread(dress_url)
    if dress_img is None:
        return {
            "status": "failed",
            "error_type": "dress_image_missing",
            "message": "Failed to load the dress image.",
            "data": None
        }

    rgba = bake_shading(garment_cutout(dress_img))
    smoother = _PointSmoother()
    
    def pt(i, key):
        return smoother.smooth(key, (lm[i].x * W, lm[i].y * H))

    P = {
        "Lsh": pt(11, "Lsh"), "Rsh": pt(12, "Rsh"),
        "Lhip": pt(23, "Lhip"), "Rhip": pt(24, "Rhip"),
    }
    if lm[25].visibility >= MIN_VIS and lm[26].visibility >= MIN_VIS:
        P["Lknee"] = pt(25, "Lknee")
        P["Rknee"] = pt(26, "Rknee")

    shoulder_w = float(np.linalg.norm(P["Rsh"] - P["Lsh"])) + 1e-3
    hip_w = float(np.linalg.norm(P["Rhip"] - P["Lhip"])) + 1e-3

    ctrl = _build_controls(P, shoulder_w, hip_w)
    L, R = _sample_controls(ctrl, 22)
    layer = assemble_layer(rgba, L, R, H, W)

    match_lighting(layer, frame)

    person_mask = None
    if res.segmentation_masks:
        sm = res.segmentation_masks[0].numpy_view()
        person_mask = (np.clip(sm, 0, 1) * 255).astype(np.uint8)
        if person_mask.shape[:2] != (H, W):
            person_mask = cv2.resize(person_mask, (W, H))

    skin_m = skin_mask(frame)
    apply_occlusion(layer, person_mask, skin_m)

    draw_contact_shadow(frame, layer)
    composite_over(frame, layer)

    # 6. Success -> Overlayed image ko save karein
    file_name = f"{current_user.id}_{int(datetime.now().timestamp())}.jpg"
    file_path = os.path.join(UPLOAD_DIR, file_name)
    cv2.imwrite(file_path, frame)
        
    # Database Entry
    new_tryon = models.TryOnHistory(
        user_id=current_user.id,
        product_id=product_id,
        tryon_image_url=file_path
    )
    db.add(new_tryon)
    db.commit()
    db.refresh(new_tryon)
    
    return {
        "status": "success",
        "error_type": None,
        "message": "Image processed with AR overlay successfully!",
        "data": {
            "id": new_tryon.id,
            "user_id": new_tryon.user_id,
            "product_id": new_tryon.product_id,
            "tryon_image_url": f"/{file_path}"
        }
    }