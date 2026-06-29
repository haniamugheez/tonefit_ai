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
from fastapi.responses import FileResponse, Response
from sqlalchemy import text
from sqlalchemy.orm import Session
import requests
from Authentication.database import get_db
from Authentication.auth import get_current_user
from Authentication import models
from urllib.parse import quote
import mediapipe as mp  # type: ignore
from mediapipe.tasks import python as mp_python  # type: ignore
from mediapipe.tasks.python import vision as mp_vision  # type: ignore
from Product_Management.brand import generate_presigned_url, s3_client, BUCKET_NAME


POSE_PATH = "models/pose_landmarker_heavy.task"

def ensure_pose_model():
    if not os.path.exists(POSE_PATH):
        raise FileNotFoundError(
            f"Pose model not found at '{POSE_PATH}'. "
            "Download it from: https://storage.googleapis.com/mediapipe-models/"
            "pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task"
        )

def read_image_from_url(url: str):
    try:
        print(f"DEBUG: Downloading: {url[:80]}")
        encoded_url = quote(url, safe=':/?=&+%')
        response = requests.get(encoded_url, timeout=15)
        print(f"DEBUG: Status: {response.status_code}")
        if response.status_code != 200:
            print(f"DEBUG: Failed body: {response.text[:100]}")
            return None
        img_array = np.frombuffer(response.content, np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        if img is None:
            print("DEBUG: imdecode failed")
            return None
        print(f"DEBUG: Image loaded ✅ shape={img.shape}")
        return img
    except Exception as e:
        print(f"ERROR reading image: {e}")
        return None

def _white_bg_alpha(bgr: np.ndarray) -> np.ndarray:
    """Fallback cutout: treat a bright/near-white studio background as transparent."""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    _, background = cv2.threshold(gray, 235, 255, cv2.THRESH_BINARY)
    alpha = cv2.bitwise_not(background)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    alpha = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, kernel)
    return alpha


def garment_cutout(dress_img: np.ndarray) -> np.ndarray:
    """Remove the garment's background so only the dress is overlaid.

    Uses GrabCut seeded with an inset rectangle (the garment is assumed roughly
    centered in a product shot). Falls back to near-white background removal if
    GrabCut yields an empty/degenerate mask.
    """
    if dress_img.shape[2] == 4:
        bgr = cv2.cvtColor(dress_img, cv2.COLOR_BGRA2BGR)
    else:
        bgr = dress_img

    h, w = bgr.shape[:2]
    try:
        mask = np.zeros((h, w), np.uint8)
        bgd_model = np.zeros((1, 65), np.float64)
        fgd_model = np.zeros((1, 65), np.float64)
        mx, my = max(1, int(w * 0.08)), max(1, int(h * 0.08))
        rect = (mx, my, w - 2 * mx, h - 2 * my)
        cv2.grabCut(bgr, mask, rect, bgd_model, fgd_model, 5, cv2.GC_INIT_WITH_RECT)

        alpha = np.where(
            (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0
        ).astype(np.uint8)

        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        alpha = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, kernel)
        alpha = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, kernel)
        alpha = cv2.GaussianBlur(alpha, (5, 5), 0)

        # Reject obviously failed cutouts (almost nothing kept).
        if int(alpha.sum()) < int(255 * h * w * 0.02):
            raise ValueError("GrabCut produced an empty mask")
    except Exception:
        alpha = _white_bg_alpha(bgr)

    rgba = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = alpha
    return rgba

def bake_shading(rgba: np.ndarray) -> np.ndarray:
    """Add subtle depth: a vertical light gradient plus edge ambient occlusion."""
    h, w = rgba.shape[:2]
    alpha = rgba[:, :, 3]
    if alpha.max() == 0:
        return rgba

    # Slightly brighter at the top, darker toward the hem.
    grad = np.linspace(1.05, 0.85, h, dtype=np.float32).reshape(h, 1)

    # Darken near the garment edges (ambient occlusion) using a distance transform.
    dist = cv2.distanceTransform(alpha, cv2.DIST_L2, 5)
    if dist.max() > 0:
        dist = dist / dist.max()
    ao = (0.6 + 0.4 * dist).astype(np.float32)

    shade = grad * ao
    for c in range(3):
        rgba[:, :, c] = np.clip(
            rgba[:, :, c].astype(np.float32) * shade, 0, 255
        ).astype(np.uint8)
    return rgba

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

def _build_controls(P: dict, shoulder_w: float, hip_w: float) -> dict:
    return {"P": P, "shoulder_w": shoulder_w, "hip_w": hip_w}

def _sample_controls(ctrl: dict, n: int):
    P = ctrl["P"]
    L = np.linspace(P["Lsh"], P["Lhip"], n)
    R = np.linspace(P["Rsh"], P["Rhip"], n)
    return L, R

def assemble_layer(rgba: np.ndarray, L, R, H: int, W: int) -> np.ndarray:
    """Warp the garment onto the body using the shoulder/hip landmarks.

    Maps the four garment corners to the (widened) shoulder and hip points via a
    perspective transform so the dress follows body angle, instead of a flat
    rectangular paste. Falls back to a bounding-box resize on any failure.
    """
    layer = np.zeros((H, W, 4), dtype=np.uint8)
    h, w = rgba.shape[:2]

    def widen(a, b, factor):
        mid = (a + b) / 2.0
        return mid + (a - mid) * factor, mid + (b - mid) * factor

    try:
        l_sh, r_sh = L[0], R[0]
        l_hip, r_hip = L[-1], R[-1]

        # Garment is wider than the skeleton points; hips a touch narrower.
        tl, tr = widen(l_sh, r_sh, 1.35)
        bl0, br0 = widen(l_hip, r_hip, 1.25)

        # Extend below the hips for dress length, and lift the top for a collar.
        drop_l, drop_r = (bl0 - tl), (br0 - tr)
        bl = bl0 + drop_l * 0.45
        br = br0 + drop_r * 0.45
        tl = tl - drop_l * 0.08
        tr = tr - drop_r * 0.08

        src = np.float32([[0, 0], [w, 0], [0, h], [w, h]])
        dst = np.float32([tl, tr, bl, br])
        M = cv2.getPerspectiveTransform(src, dst)
        layer = cv2.warpPerspective(
            rgba, M, (W, H),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0, 0),
        )
    except Exception:
        x_min = max(0, int(min(L[:, 0].min(), R[:, 0].min())))
        x_max = min(W, int(max(L[:, 0].max(), R[:, 0].max())))
        y_min = max(0, int(min(L[:, 1].min(), R[:, 1].min())))
        y_max = min(H, int(max(L[:, 1].max(), R[:, 1].max())))
        if x_max > x_min and y_max > y_min:
            layer[y_min:y_max, x_min:x_max] = cv2.resize(
                rgba, (x_max - x_min, y_max - y_min)
            )
    return layer

def match_lighting(layer: np.ndarray, frame: np.ndarray):
    if layer[:, :, 3].max() == 0:
        return
    avg_brightness = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).mean() / 128.0
    for c in range(3):
        layer[:, :, c] = np.clip(
            layer[:, :, c] * avg_brightness, 0, 255
        ).astype(np.uint8)

def skin_mask(frame: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    lower = np.array([0, 20, 70], dtype=np.uint8)
    upper = np.array([20, 255, 255], dtype=np.uint8)
    return cv2.inRange(hsv, lower, upper)

def apply_occlusion(layer: np.ndarray, person_mask, skin_m: np.ndarray):
    if person_mask is None or skin_m is None:
        return
    occlusion = cv2.bitwise_and(person_mask, skin_m)
    layer[:, :, 3] = cv2.subtract(layer[:, :, 3], occlusion)

def draw_contact_shadow(frame: np.ndarray, layer: np.ndarray):
    """Darken the frame beneath the garment silhouette to ground it visually.

    Must be called BEFORE composite_over so the garment is drawn on top of its
    own shadow.
    """
    alpha = layer[:, :, 3]
    if alpha.max() == 0:
        return

    shadow = cv2.GaussianBlur(alpha, (31, 31), 0).astype(np.float32) / 255.0
    shift = max(2, int(frame.shape[0] * 0.01))
    shadow = np.roll(shadow, shift, axis=0)  # offset downward
    shadow = (shadow * 0.35)[:, :, None]      # shadow strength
    frame[:] = (frame.astype(np.float32) * (1.0 - shadow)).astype(np.uint8)

def composite_over(frame: np.ndarray, layer: np.ndarray):
    alpha = layer[:, :, 3:4].astype(float) / 255.0
    bgr = layer[:, :, :3].astype(float)
    frame[:] = (bgr * alpha + frame.astype(float) * (1 - alpha)).astype(np.uint8)


def upload_tryon_to_s3(frame: np.ndarray, key: str) -> str:
    """Encode a BGR frame to JPEG and upload it to S3. Returns the object key."""
    ok, buffer = cv2.imencode(".jpg", frame)
    if not ok:
        raise ValueError("Failed to encode try-on image to JPEG")
    s3_client.put_object(
        Bucket=BUCKET_NAME,
        Key=key,
        Body=buffer.tobytes(),
        ContentType="image/jpeg",
    )
    return key


def download_tryon_from_s3(key: str) -> bytes:
    """Fetch the raw bytes of a try-on image stored in S3."""
    obj = s3_client.get_object(Bucket=BUCKET_NAME, Key=key)
    return obj["Body"].read()


router = APIRouter(prefix="/tryon", tags=["TryOn"])
UPLOAD_DIR = "user_data/tryon_results"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/capture")
async def save_tryon_image(
    product_id: int,
    image_file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # 1. Product fetch karo
    product_query = text("SELECT image_url, name FROM products WHERE id = :p_id LIMIT 1")
    product_row = db.execute(product_query, {"p_id": product_id}).fetchone()

    if not product_row:
        return {
            "status": "failed",
            "error_type": "product_not_found",
            "message": "Product not found.",
            "data": None
        }

    # 2. Presigned URL banao
    dress_url = generate_presigned_url(product_row.image_url)
    print(f"DEBUG dress_url: {dress_url[:80]}")

    # 3. User image load karo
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
            "message": "Invalid image file.",
            "data": None
        }

    H, W = frame.shape[:2]

    # 4. Pose model check
    try:
        ensure_pose_model()
    except FileNotFoundError as e:
        return {
            "status": "failed",
            "error_type": "model_missing",
            "message": str(e),
            "data": None
        }

    # 5. Pose detect karo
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

    if not res.pose_landmarks:
        return {
            "status": "failed",
            "error_type": "no_human_detected",
            "message": "No human detected!",
            "data": None
        }

    lm = res.pose_landmarks[0]
    MIN_VIS = 0.5
    need = [lm[11], lm[12], lm[23], lm[24]]

    if not all(getattr(p, "visibility", 1.0) >= MIN_VIS for p in need):
        return {
            "status": "failed",
            "error_type": "low_visibility",
            "message": "Too far! Come closer.",
            "data": None
        }

    # 6. ✅ Dress image URL se download karo
    dress_img = read_image_from_url(dress_url)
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

    # 8. Save karo — S3 par upload karo (agar fail ho to local disk fallback)
    file_name = f"user{current_user.id}_{int(datetime.now().timestamp())}.jpg"
    s3_key = f"tryon_results/{file_name}"
    try:
        stored_ref = upload_tryon_to_s3(frame, s3_key)
    except Exception as e:
        print(f"WARN: S3 upload failed ({e}); saving locally.")
        file_path = os.path.join(UPLOAD_DIR, file_name)
        cv2.imwrite(file_path, frame)
        stored_ref = file_path

    new_tryon = models.TryOnHistory(
        user_id=current_user.id,
        product_id=product_id,
        tryon_image_url=stored_ref
    )
    db.add(new_tryon)
    db.commit()
    db.refresh(new_tryon)

    return {
        "status": "success",
        "error_type": None,
        "message": "AR try-on saved!",
        "data": {
            "id": new_tryon.id,
            "user_id": new_tryon.user_id,
            "product_id": new_tryon.product_id,
            "tryon_image_url": f"/tryon/result/{new_tryon.id}"
        }
    }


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

    if record.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied.")

    # Older records store a local path; newer ones store an S3 object key.
    stored_ref = record.tryon_image_url
    if os.path.exists(stored_ref):
        return FileResponse(stored_ref, media_type="image/jpeg")

    try:
        image_bytes = download_tryon_from_s3(stored_ref)
    except Exception:
        raise HTTPException(status_code=404, detail="Image file not found.")

    return Response(content=image_bytes, media_type="image/jpeg")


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
                "id": r.id,
                "product_id": r.product_id,
                "tryon_image_url": f"/tryon/result/{r.id}"
            }
            for r in records
        ]
    }