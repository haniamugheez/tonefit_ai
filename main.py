"""ToneFit AI — FastAPI application entry point.

This module bootstraps the ToneFit AI backend, an AI fashion platform whose
flow runs user authentication -> skin-tone analysis -> outfit recommendations
-> AR virtual try-on -> cart/checkout/payments.

Architecturally the project is a modular monolith. The ``Authentication``
package is the shared core (database session, SQLAlchemy models, Pydantic
schemas, JWT auth, and user CRUD), while each feature lives in its own package
and exposes an ``APIRouter``. This file wires everything together: it
initializes the database schema, creates the FastAPI app, configures CORS,
provisions and mounts static file storage, registers every feature router, and
defines the authentication, profile-management, and recommendation endpoints
inline.
"""

from dotenv import load_dotenv
load_dotenv()
import os
import shutil
import uuid
from fastapi import FastAPI, Depends, HTTPException, status, File, UploadFile
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from Authentication.database import get_db, Base, engine
import Authentication.models as models
import Authentication.schemas as schemas
from Authentication import crud
from Authentication.auth import create_access_token, get_current_user, authenticate_user
from Skintone_analysis_recommendation.skintone import router as skin_router
from Skintone_analysis_recommendation.recommendation_engine import rank_products
from Product_Management.product import router as products_router
from Cart_Management.cart import router as cart_router
from Payment_Management.payment import router as payment_router
from Product_Management import brand
from Payment_Management import payment
from fastapi.security import OAuth2PasswordRequestForm
from Authentication.auth import router as auth_router
from fastapi.middleware.cors import CORSMiddleware
from Authentication.auth import authenticate_user
from Product_Management.brand import router as brand_router
from TryOn_Management.tryon import router as tryon_router
from Payment_Management import payment


# Create all tables declared on the shared SQLAlchemy metadata at startup.
models.Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="ToneFit API",
    description="AI Fashion Recommendation & Profile Management",
    version="1.0.0",
    docs_url="/docs",
    redoc_url=None
)

# Origins are sourced from the ALLOWED_ORIGINS env var (comma-separated) so the
# allowlist can differ per environment. A wildcard must never be combined with
# credentialed requests, hence explicit origins are required.
ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost,http://localhost:3000,http://127.0.0.1",
    ).split(",")
    if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Ensure local storage directories for uploaded assets exist before mounting.
REQUIRED_FOLDERS = ["static/profile_pics", "static/skin_data"]
for folder in REQUIRED_FOLDERS:
    if not os.path.exists(folder):
        os.makedirs(folder)

app.mount("/static", StaticFiles(directory="static"), name="static")

# Register each feature package's router under the single application instance.
app.include_router(skin_router)
app.include_router(products_router)
app.include_router(cart_router)
app.include_router(payment.router)
app.include_router(brand_router)
app.include_router(tryon_router)


@app.post("/register", response_model=schemas.UserOut, tags=["Authentication"])
def register(user: schemas.UserRegister, db: Session = Depends(get_db)):
    """Register a new user, persist the account, and trigger phone OTP delivery.

    Public endpoint. Rejects duplicate emails and out-of-bounds password
    lengths, then dispatches a verification OTP to the user's phone number.
    """
    if crud.get_user_by_email(db, user.email):
        raise HTTPException(status_code=400, detail="Email already registered")

    if len(user.password) < 8:
        raise HTTPException(status_code=400, detail="Password should be at least 8 characters long")

    if len(user.password) > 100:
        raise HTTPException(status_code=400, detail="Password is too long. Please choose a shorter password.")

    user_data = user.model_dump() if hasattr(user, 'model_dump') else user.dict()
    user_data.pop("confirm_password")
    new_user = crud.create_user(db, user_data)

    crud.send_otp_to_user(db, new_user.phone_number)

    return new_user

@app.post("/verify-otp", tags=["Authentication"])
def verify_otp(payload: schemas.VerifyOTP, db: Session = Depends(get_db)):
    """Verify a user's phone OTP and activate their account.

    Public endpoint. In DEBUG mode a master bypass code is accepted to ease
    testing; otherwise the submitted code must match the stored OTP.
    """
    user = db.query(models.User).filter(models.User.phone_number == payload.phone_number).first()
    if not user:
        raise HTTPException(status_code=400, detail="User not found with this phone number")

    if os.getenv("DEBUG") == "true" and payload.otp_code == "123456":
        user.is_active = True
        db.commit()
        db.refresh(user)
        return {"message": "OTP Verified Successfully via Master Bypass. You can now login."}

    if payload.otp_code == user.otp_code:
        user.is_active = True
        db.commit()
        db.refresh(user)
        return {"message": "OTP Verified Successfully. You can now login."}
    else:
        raise HTTPException(status_code=400, detail="Invalid OTP code")

@app.post("/login", response_model=schemas.Token, tags=["Authentication"])
def login_user(user: schemas.UserLogin, db: Session = Depends(get_db)):
    """Authenticate via email/password and return a JWT bearer access token.

    Public endpoint.
    """
    db_user = authenticate_user(db, email=user.email, password=user.password)
    if not db_user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    token = create_access_token({"sub": db_user.email})
    return {"access_token": token, "token_type": "bearer"}

@app.post("/auth/swagger-login", response_model=schemas.Token, include_in_schema=True, tags=["Authentication"])
def swagger_login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Authenticate using the OAuth2 form payload and return a JWT bearer token.

    Public endpoint; exists so Swagger UI's built-in "Authorize" form can log in.
    """
    db_user = authenticate_user(db, email=form_data.username, password=form_data.password)
    if not db_user:
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({"sub": db_user.email})
    return {"access_token": token, "token_type": "bearer"}


@app.get("/profile", response_model=schemas.UserOut, tags=["Profile Management"])
def read_profile(current_user: models.User = Depends(get_current_user)):
    """Return the authenticated user's profile. Requires a valid JWT."""
    return current_user

@app.post("/profile/upload-image", tags=["Profile Management"])
async def upload_profile_image(
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Store an uploaded profile image and link it to the current user.

    Requires a valid JWT. Persists the file to local static storage under a
    UUID-based name and updates the user's image path.
    """
    extension = file.filename.split(".")[-1]
    file_name = f"{current_user.id}_profile_{uuid.uuid4().hex}.{extension}"
    file_path = os.path.join("static/profile_pics", file_name)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    web_path = f"/static/profile_pics/{file_name}"
    crud.update_user_image(db, current_user.id, web_path)
    return {"message": "Image uploaded successfully", "path": web_path}


from datetime import datetime, timedelta

@app.post("/forgot-password", tags=["Authentication"])
def forgot_password(payload: schemas.ForgotPassword, db: Session = Depends(get_db)):
    """Issue a password-reset OTP for the given email and set its expiry.

    Public endpoint. Uses a static OTP with a 10-minute expiry for testing.
    """
    user = crud.get_user_by_email(db, payload.email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.otp_code = "123456"

    user.otp_expires_at = datetime.utcnow() + timedelta(minutes=10)

    db.commit()

    return {"message": "OTP sent to your email (Use '123456' for testing)"}

@app.post("/reset-password", tags=["Authentication"])
def reset_password(payload: schemas.ResetPassword, db: Session = Depends(get_db)):
    """Reset a user's password after validating the OTP and matching passwords.

    Public endpoint.
    """
    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    success = crud.reset_user_password(db, payload.email, payload.new_password, payload.otp_code)
    if not success:
        raise HTTPException(status_code=400, detail="Invalid OTP or Email")
    return {"message": "Password reset successfully"}


@app.delete("/profile", tags=["Profile Management"])
def delete_profile(
    payload: schemas.DeleteAccount,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Soft-delete the authenticated user's account after password verification.

    Requires a valid JWT.
    """

    success = crud.soft_delete_user(db, current_user.id, payload.password)

    if not success:
        raise HTTPException(status_code=400, detail="Invalid password")

    return {"message": "Account successfully deleted"}

@app.post("/resend-otp", response_model=schemas.OTPStatus, tags=["Authentication"])
def resend_otp(payload: schemas.ResendOTP, db: Session = Depends(get_db)):
    """Resend a verification OTP, enforcing a 30-second resend cooldown.

    Public endpoint. Returns cooldown status when a resend is not yet allowed.
    """

    can_resend, seconds_left = crud.can_resend_otp(db, payload.phone_number)

    if not can_resend:
        return {
            "can_resend": False,
            "seconds_until_resend": seconds_left,
            "message": f"Please wait {seconds_left} seconds before requesting a new OTP"
        }

    user = crud.send_otp_to_user(db, payload.phone_number)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return {
        "can_resend": True,
        "seconds_until_resend": 0,
        "message": "OTP sent successfully (Use '1234' for testing)"
    }

@app.post("/change-password", tags=["Profile Management"])
def change_password(
    payload: schemas.PasswordReset,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update the password for the currently authenticated user.

    Requires a valid JWT.
    """

    success = crud.update_password(db, current_user.id, payload.new_password)

    if not success:
        raise HTTPException(status_code=400, detail="Failed to update password")

    return {"message": "Password changed successfully"}

@app.get("/recommendations", tags=["Core Features"])
async def get_dresses(
    category: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Recommend products for a category based on the user's latest skin tone.

    Requires a valid JWT. Validates the category, requires a prior skin-tone
    analysis, and returns matching products with presigned S3 image URLs.
    """
    from Product_Management.brand import generate_presigned_url

    VALID_CATEGORIES = ["Party Wear", "Summer Wear", "Winter wear", "Shaddi wear"]

    if category not in VALID_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Valid options: {VALID_CATEGORIES}"
        )

    latest_analysis = db.query(models.SkinToneAnalysis).filter(
        models.SkinToneAnalysis.user_id == current_user.id
    ).order_by(models.SkinToneAnalysis.created_at.desc()).first()

    if not latest_analysis:
        raise HTTPException(
            status_code=400,
            detail="Please do skin tone analysis first (Camera screen)"
        )

    tone = latest_analysis.detected_tone

    products = db.query(models.Product).filter(
        models.Product.main_category == category
    ).all()

    # Rank tone-flattering colours first so recommendations reflect skin tone.
    products = rank_products(products, tone)

    # Generate a fresh presigned URL per product so private S3 objects remain
    # accessible to the client only for a limited time.
    products_list = [
        {
            "id":            p.id,
            "name":          p.name,
            "price":         p.price,
            "brand_name":    p.brand_name,
            "main_category": p.main_category,
            "image_url":     generate_presigned_url(p.image_url),
        }
        for p in products
    ]

    return {
        "user": f"{current_user.first_name} {current_user.last_name}",
        "detected_tone": tone,
        "selected_category": category,
        "recommendations": products_list
    }

@app.get("/", tags=["General"])
def home():
    """Health/landing endpoint returning a basic API status payload. Public."""
    return {"message": "Welcome to ToneFit AI API", "status": "Active"}
