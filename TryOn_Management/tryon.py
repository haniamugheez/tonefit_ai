# import os
# import sys
# # sys.path.append(os.path.dirname(os.path.abspath(__file__)))
# from datetime import datetime
# import numpy as np
# import cv2
# from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
# from sqlalchemy import text
# from sqlalchemy.orm import Session

# from Authentication.database import get_db
# from Authentication.auth import get_current_user
# from Authentication import models

# # 1. Path register ho gaya



# from tryon import (
#     ensure_pose_model, garment_cutout, bake_shading, _PointSmoother,
#     _build_controls, _sample_controls, assemble_layer, match_lighting,
#     skin_mask, apply_occlusion, draw_contact_shadow, composite_over, POSE_PATH
# )

# import mediapipe as mp  # type: ignore
# from mediapipe.tasks import python as mp_python  # type: ignore
# from mediapipe.tasks.python import vision as mp_vision  # type: ignore

# router = APIRouter(prefix="/tryon", tags=["TryOn"])

# UPLOAD_DIR = "static/tryon_data"
# os.makedirs(UPLOAD_DIR, exist_ok=True)


# @router.post("/capture")
# async def save_tryon_image(
#     product_id: int,
#     image_file: UploadFile = File(...),
#     db: Session = Depends(get_db),
#     current_user: models.User = Depends(get_current_user)
# ):
#     # 1. Database se product/dress fetch karein
#     product_query = text("SELECT image_url, name FROM products WHERE id = :p_id LIMIT 1")
#     product_row = db.execute(product_query, {"p_id": product_id}).fetchone()
    
#     if not product_row:
#         return {
#             "status": "failed",
#             "error_type": "product_not_found",
#             "message": "Product/Dress not found in database",
#             "data": None
#         }
    
#     dress_url = product_row.image_url  

#     # 2. Uploaded snapshot ko image frame mein convert karein
#     try:
#         file_bytes = await image_file.read()
#         nparr = np.frombuffer(file_bytes, np.uint8)
#         frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
#         if frame is None:
#             raise ValueError()
#     except Exception:
#         return {
#             "status": "failed",
#             "error_type": "invalid_file",
#             "message": "Invalid image file format uploaded. Please upload a proper photo.",
#             "data": None
#         }

#     H, W = frame.shape[:2]

#     # 3. MediaPipe Pose Initializer Setup
#     ensure_pose_model()
#     pose = mp_vision.PoseLandmarker.create_from_options(
#         mp_vision.PoseLandmarkerOptions(
#             base_options=mp_python.BaseOptions(model_asset_path=POSE_PATH),
#             running_mode=mp_vision.RunningMode.IMAGE,
#             output_segmentation_masks=True
#         )
#     )

#     mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
#     res = pose.detect(mp_img)

#     # 4. Pose detection validations checking (No exceptions thrown, custom messages instead)
#     if not res.pose_landmarks:
#         return {
#             "status": "failed",
#             "error_type": "no_human_detected",
#             "message": "no human detect it! Please stand infront of camera.",
#             "data": None
#         }

#     lm = res.pose_landmarks[0]
#     MIN_VIS = 0.5
#     need = [lm[11], lm[12], lm[23], lm[24]]  # Shoulder aur Hips landmarks
    
#     # Check ke kya body bohot zyada dur hai ya visibility kharab hai?
#     if not all((getattr(p, "visibility", 1.0) >= MIN_VIS) for p in need):
#         return {
#             "status": "failed",
#             "error_type": "low_visibility",
#             "message": "You're too far, please come closer.",
#             "data": None
#         }

#     # 5. Core AR Realism Pipeline (Sirf tab chalega jab upar wale checks clear hon)
#     dress_img = cv2.imread(dress_url)
#     if dress_img is None:
#         return {
#             "status": "failed",
#             "error_type": "dress_image_missing",
#             "message": "Failed to load the dress image.",
#             "data": None
#         }

#     rgba = bake_shading(garment_cutout(dress_img))
#     smoother = _PointSmoother()
    
#     def pt(i, key):
#         return smoother.smooth(key, (lm[i].x * W, lm[i].y * H))

#     P = {
#         "Lsh": pt(11, "Lsh"), "Rsh": pt(12, "Rsh"),
#         "Lhip": pt(23, "Lhip"), "Rhip": pt(24, "Rhip"),
#     }
#     if lm[25].visibility >= MIN_VIS and lm[26].visibility >= MIN_VIS:
#         P["Lknee"] = pt(25, "Lknee")
#         P["Rknee"] = pt(26, "Rknee")

#     shoulder_w = float(np.linalg.norm(P["Rsh"] - P["Lsh"])) + 1e-3
#     hip_w = float(np.linalg.norm(P["Rhip"] - P["Lhip"])) + 1e-3

#     ctrl = _build_controls(P, shoulder_w, hip_w)
#     L, R = _sample_controls(ctrl, 22)
#     layer = assemble_layer(rgba, L, R, H, W)

#     match_lighting(layer, frame)

#     person_mask = None
#     if res.segmentation_masks:
#         sm = res.segmentation_masks[0].numpy_view()
#         person_mask = (np.clip(sm, 0, 1) * 255).astype(np.uint8)
#         if person_mask.shape[:2] != (H, W):
#             person_mask = cv2.resize(person_mask, (W, H))

#     skin_m = skin_mask(frame)
#     apply_occlusion(layer, person_mask, skin_m)

#     draw_contact_shadow(frame, layer)
#     composite_over(frame, layer)

#     # 6. Success -> Overlayed image ko save karein
#     file_name = f"{current_user.id}_{int(datetime.now().timestamp())}.jpg"
#     file_path = os.path.join(UPLOAD_DIR, file_name)
#     cv2.imwrite(file_path, frame)
        
#     # Database Entry
#     new_tryon = models.TryOnHistory(
#         user_id=current_user.id,
#         product_id=product_id,
#         tryon_image_url=file_path
#     )
#     db.add(new_tryon)
#     db.commit()
#     db.refresh(new_tryon)
    
#     return {
#         "status": "success",
#         "error_type": None,
#         "message": "Image processed with AR overlay successfully!",
#         "data": {
#             "id": new_tryon.id,
#             "user_id": new_tryon.user_id,
#             "product_id": new_tryon.product_id,
#             "tryon_image_url": f"/{file_path}"
#         }
#     }

import os
import sys
from datetime import datetime
import numpy as np
import cv2
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from Authentication.database import get_db
from Authentication.auth import get_current_user
from Authentication import models

import mediapipe as mp  # type: ignore
from mediapipe.tasks import python as mp_python  # type: ignore
from mediapipe.tasks.python import vision as mp_vision  # type: ignore


# ═══════════════════════════════════════════════════════════════
#  POSE MODEL
# ═══════════════════════════════════════════════════════════════

POSE_PATH = "models/pose_landmarker_heavy.task"

def ensure_pose_model():
    if not os.path.exists(POSE_PATH):
        raise FileNotFoundError(
            f"Pose model not found at '{POSE_PATH}'. "
            "Download it from: https://storage.googleapis.com/mediapipe-models/"
            "pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task"
        )


# ═══════════════════════════════════════════════════════════════
#  GARMENT PROCESSING
# ═══════════════════════════════════════════════════════════════

def garment_cutout(dress_img: np.ndarray) -> np.ndarray:
    """Convert dress image to BGRA (background remove placeholder)."""
    if dress_img.shape[2] == 3:
        dress_img = cv2.cvtColor(dress_img, cv2.COLOR_BGR2BGRA)
    return dress_img


def bake_shading(rgba: np.ndarray) -> np.ndarray:
    """Apply basic shading to garment."""
    return rgba


# ═══════════════════════════════════════════════════════════════
#  POINT SMOOTHER
# ═══════════════════════════════════════════════════════════════

class _PointSmoother:
    def __init__(self, alpha: float = 0.4):
        self.alpha = alpha
        self._state: dict = {}

    def smooth(self, key: str, point: tuple) -> np.ndarray:
        p = np.array(point, dtype=float)
        if key not in self._state:
            self._state[key] = p
        else:
            self._state[key] = self.alpha * p + (1 - self.alpha) * self._state[key]
        return self._state[key]


# ═══════════════════════════════════════════════════════════════
#  CONTROL POINTS
# ═══════════════════════════════════════════════════════════════

def _build_controls(P: dict, shoulder_w: float, hip_w: float) -> dict:
    return {"P": P, "shoulder_w": shoulder_w, "hip_w": hip_w}


def _sample_controls(ctrl: dict, n: int):
    P = ctrl["P"]
    L = np.linspace(P["Lsh"], P["Lhip"], n)
    R = np.linspace(P["Rsh"], P["Rhip"], n)
    return L, R


# ═══════════════════════════════════════════════════════════════
#  LAYER ASSEMBLY & COMPOSITING
# ═══════════════════════════════════════════════════════════════

def assemble_layer(rgba: np.ndarray, L, R, H: int, W: int) -> np.ndarray:
    """Warp garment onto blank BGRA canvas matching frame size."""
    layer = np.zeros((H, W, 4), dtype=np.uint8)
    x_min = int(min(L[:, 0].min(), R[:, 0].min()))
    x_max = int(max(L[:, 0].max(), R[:, 0].max()))
    y_min = int(min(L[:, 1].min(), R[:, 1].min()))
    y_max = int(max(L[:, 1].max(), R[:, 1].max()))
    x_min = max(0, x_min)
    x_max = min(W, x_max)
    y_min = max(0, y_min)
    y_max = min(H, y_max)
    if x_max > x_min and y_max > y_min:
        resized = cv2.resize(rgba, (x_max - x_min, y_max - y_min))
        layer[y_min:y_max, x_min:x_max] = resized
    return layer


def match_lighting(layer: np.ndarray, frame: np.ndarray):
    """Adjust garment brightness to match scene lighting (in-place)."""
    if layer[:, :, 3].max() == 0:
        return
    avg_brightness = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).mean() / 128.0
    for c in range(3):
        layer[:, :, c] = np.clip(
            layer[:, :, c] * avg_brightness, 0, 255
        ).astype(np.uint8)


def skin_mask(frame: np.ndarray) -> np.ndarray:
    """Return binary mask of skin-coloured pixels."""
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    lower = np.array([0, 20, 70], dtype=np.uint8)
    upper = np.array([20, 255, 255], dtype=np.uint8)
    return cv2.inRange(hsv, lower, upper)


def apply_occlusion(layer: np.ndarray, person_mask, skin_m: np.ndarray):
    """Cut out arm/neck regions from garment layer (in-place)."""
    if person_mask is None or skin_m is None:
        return
    occlusion = cv2.bitwise_and(person_mask, skin_m)
    layer[:, :, 3] = cv2.subtract(layer[:, :, 3], occlusion)


def draw_contact_shadow(frame: np.ndarray, layer: np.ndarray):
    """Soft shadow below garment (placeholder)."""
    pass


def composite_over(frame: np.ndarray, layer: np.ndarray):
    """Alpha-composite garment layer over frame (in-place)."""
    alpha = layer[:, :, 3:4].astype(float) / 255.0
    bgr   = layer[:, :, :3].astype(float)
    frame[:] = (bgr * alpha + frame.astype(float) * (1 - alpha)).astype(np.uint8)


# ═══════════════════════════════════════════════════════════════
#  ROUTER SETUP  —  Private storage (NOT inside /static)
# ═══════════════════════════════════════════════════════════════

router = APIRouter(prefix="/tryon", tags=["TryOn"])

UPLOAD_DIR = "user_data/tryon_results"   # ← private, not publicly served
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ═══════════════════════════════════════════════════════════════
#  ENDPOINT 1 — Capture & save try-on image
# ═══════════════════════════════════════════════════════════════

@router.post("/capture")
async def save_tryon_image(
    product_id: int,
    image_file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # 1. Database se product fetch karo
    product_query = text("SELECT image_url, name FROM products WHERE id = :p_id LIMIT 1")
    product_row = db.execute(product_query, {"p_id": product_id}).fetchone()

    if not product_row:
        return {
            "status": "failed",
            "error_type": "product_not_found",
            "message": "Product/Dress not found in database.",
            "data": None
        }

    dress_url = product_row.image_url

    # 2. Uploaded snapshot ko image frame mein convert karo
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
            "message": "Invalid image file. Please upload a proper photo.",
            "data": None
        }

    H, W = frame.shape[:2]

    # 3. Pose model check karo
    try:
        ensure_pose_model()
    except FileNotFoundError as e:
        return {
            "status": "failed",
            "error_type": "model_missing",
            "message": str(e),
            "data": None
        }

    # 4. MediaPipe Pose initialize karo
    pose = mp_vision.PoseLandmarker.create_from_options(
        mp_vision.PoseLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=POSE_PATH),
            running_mode=mp_vision.RunningMode.IMAGE,
            output_segmentation_masks=True
        )
    )

    mp_img = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    )
    res = pose.detect(mp_img)

    # 5. Pose detection validations
    if not res.pose_landmarks:
        return {
            "status": "failed",
            "error_type": "no_human_detected",
            "message": "No human detected! Please stand in front of the camera.",
            "data": None
        }

    lm = res.pose_landmarks[0]
    MIN_VIS = 0.5
    need = [lm[11], lm[12], lm[23], lm[24]]   # Shoulders + Hips

    if not all(getattr(p, "visibility", 1.0) >= MIN_VIS for p in need):
        return {
            "status": "failed",
            "error_type": "low_visibility",
            "message": "You are too far away. Please come closer to the camera.",
            "data": None
        }

    # 6. Dress image load karo
    dress_img = cv2.imread(dress_url)
    if dress_img is None:
        return {
            "status": "failed",
            "error_type": "dress_image_missing",
            "message": "Failed to load the dress image from server.",
            "data": None
        }

    # 7. AR Pipeline
    rgba = bake_shading(garment_cutout(dress_img))
    smoother = _PointSmoother()

    def pt(i, key):
        return smoother.smooth(key, (lm[i].x * W, lm[i].y * H))

    P = {
        "Lsh":  pt(11, "Lsh"),
        "Rsh":  pt(12, "Rsh"),
        "Lhip": pt(23, "Lhip"),
        "Rhip": pt(24, "Rhip"),
    }
    if lm[25].visibility >= MIN_VIS and lm[26].visibility >= MIN_VIS:
        P["Lknee"] = pt(25, "Lknee")
        P["Rknee"] = pt(26, "Rknee")

    shoulder_w = float(np.linalg.norm(P["Rsh"]  - P["Lsh"]))  + 1e-3
    hip_w      = float(np.linalg.norm(P["Rhip"] - P["Lhip"])) + 1e-3

    ctrl  = _build_controls(P, shoulder_w, hip_w)
    L, R  = _sample_controls(ctrl, 22)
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

    # 8. Private folder mein save karo (static se bahar)
    file_name = f"user{current_user.id}_{int(datetime.now().timestamp())}.jpg"
    file_path = os.path.join(UPLOAD_DIR, file_name)
    cv2.imwrite(file_path, frame)

    # 9. Database entry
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
        "message": "AR try-on image saved successfully!",
        "data": {
            "id":             new_tryon.id,
            "user_id":        new_tryon.user_id,
            "product_id":     new_tryon.product_id,
            "tryon_image_url": f"/tryon/result/{new_tryon.id}"  # secure URL
        }
    }


# ═══════════════════════════════════════════════════════════════
#  ENDPOINT 2 — Securely serve try-on image (sirf apni photo)
# ═══════════════════════════════════════════════════════════════

@router.get("/result/{tryon_id}")
async def get_tryon_result(
    tryon_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    record = db.query(models.TryOnHistory).filter(
        models.TryOnHistory.id == tryon_id
    ).first()

    if not record:
        raise HTTPException(status_code=404, detail="Try-on record not found.")

    # ✅ Sirf apni khud ki photo dekh sakta hai
    if record.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied.")

    if not os.path.exists(record.tryon_image_url):
        raise HTTPException(status_code=404, detail="Image file not found on server.")

    return FileResponse(record.tryon_image_url, media_type="image/jpeg")


# ═══════════════════════════════════════════════════════════════
#  ENDPOINT 3 — User ki saari try-on history
# ═══════════════════════════════════════════════════════════════

@router.get("/history")
async def get_tryon_history(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    records = db.query(models.TryOnHistory).filter(
        models.TryOnHistory.user_id == current_user.id
    ).order_by(models.TryOnHistory.id.desc()).all()

    return {
        "status": "success",
        "data": [
            {
                "id":             r.id,
                "product_id":     r.product_id,
                "tryon_image_url": f"/tryon/result/{r.id}"
            }
            for r in records
        ]
    }