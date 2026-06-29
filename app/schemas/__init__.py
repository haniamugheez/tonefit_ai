"""API request/response schema (DTO) layer for ToneFit AI.

This module defines the Pydantic models that form the data-transfer-object
boundary between the FastAPI HTTP layer and the application core. They are used
for two purposes:

- Request validation: incoming JSON bodies are parsed and validated against
  these models before reaching endpoint handlers.
- Response serialization: ORM entities and computed values are serialized out
  through these models (those with ``Config.from_attributes`` map directly from
  SQLAlchemy objects).

The schemas span the shared authentication core (registration, login, OTP,
password reset) as well as feature domains layered on top of it (skin-tone
analysis, brands, addresses, checkout, orders, and reviews).
"""

from pydantic import BaseModel, EmailStr, validator
from typing import Optional
from datetime import datetime


class UserRegister(BaseModel):
    """Request body for user registration.

    Captures the new user's identity and credentials. Enforces that the two
    submitted passwords match before the account is created.
    """

    first_name: str
    last_name: str
    phone_number: str
    email: EmailStr
    password: str
    confirm_password: str

    @validator("confirm_password")
    def passwords_match(cls, v, values):
        # Reject the payload when the confirmation does not equal the password.
        if "password" in values and v != values["password"]:
            raise ValueError("Passwords do not match!")
        return v


class UserLogin(BaseModel):
    """Request body for the login endpoint (email plus password)."""

    email: EmailStr
    password: str


class UserOut(BaseModel):
    """Response model exposing the public user profile.

    Serialized directly from the user ORM entity for profile and authenticated
    API responses.
    """

    id: int
    first_name: str
    last_name: str
    phone_number: str
    email: EmailStr
    is_active: bool
    is_deleted: bool
    profile_image: Optional[str] = None

    class Config:
        from_attributes = True


class Token(BaseModel):
    """Response model carrying an issued access token and its type."""

    access_token: str
    token_type: str


class VerifyOTP(BaseModel):
    """Request body for OTP verification that activates a registered account."""

    phone_number: str
    otp_code: str


class PasswordReset(BaseModel):
    """Request body for changing the password of an authenticated user.

    Used when the user is already logged in and wants to set a new password.
    """

    new_password: str
    confirm_password: str

    @validator("confirm_password")
    def passwords_match(cls, v, values):
        # Ensure the confirmation matches the new password.
        if "new_password" in values and v != values["new_password"]:
            raise ValueError("Passwords do not match!")
        return v


class ForgotPassword(BaseModel):
    """Request body for step 1 of password recovery: identify by email."""

    email: EmailStr


class ResetPassword(BaseModel):
    """Request body for step 2 of password recovery.

    Confirms the emailed OTP together with the new password (and its
    confirmation) to complete the reset.
    """

    email: EmailStr
    otp_code: str
    new_password: str
    confirm_password: str

    @validator("confirm_password")
    def passwords_match(cls, v, values):
        # Ensure the confirmation matches the new password.
        if "new_password" in values and v != values["new_password"]:
            raise ValueError("Passwords do not match!")
        return v


class DeleteAccount(BaseModel):
    """Request body for account deletion; password confirms the user's intent."""

    password: str


class ResendOTP(BaseModel):
    """Request body to resend an OTP to the given phone number."""

    phone_number: str


class OTPStatus(BaseModel):
    """Response model describing OTP resend availability and cooldown."""

    can_resend: bool
    seconds_until_resend: int
    message: str


class SkinToneResponse(BaseModel):
    """Response model for a detected skin-tone analysis result."""

    id: int
    detected_tone: str
    hex_code: str

    class Config:
        from_attributes = True


class BrandResponse(BaseModel):
    """Response model for a fashion brand, including the user's favorite flag."""

    id: int
    name: str
    description: Optional[str] = None
    image_url: Optional[str] = None
    is_favorite: bool = False

    class Config:
        from_attributes = True


class AddressCreate(BaseModel):
    """Request body for creating a delivery address."""

    full_name: str
    phone_number: str
    province: str
    city: str
    area_code: Optional[str] = None
    complete_address: str
    label: str = "Home"


class AddressResponse(AddressCreate):
    """Response model for a stored address, extending the create payload with identifiers."""

    id: int
    user_id: int

    class Config:
        from_attributes = True


class CheckoutRequest(BaseModel):
    """Request body for initiating checkout with a delivery address and payment method."""

    delivery_address: str
    payment_method: str


class OrderItemResponse(BaseModel):
    """Response model for a single line item within an order."""

    id: int
    product_id: int
    quantity: int
    size: str
    brand_name: str
    price: float

    class Config:
        from_attributes = True


class OrderResponse(BaseModel):
    """Response model for a placed order and its constituent line items."""

    id: int
    delivery_address: str
    payment_method: str
    status: str
    created_at: datetime
    items: List[OrderItemResponse]

    class Config:
        from_attributes = True


class ReviewCreate(BaseModel):
    """Request body for submitting a product review (rating and comment)."""

    product_id: int
    rating: int
    comment: str


class CheckoutDetails(BaseModel):
    """Request body carrying full checkout details, including optional card data.

    Card fields are optional so that cash-on-delivery (COD) checkouts validate
    without supplying payment-card information.
    """

    delivery_address: str
    payment_method: str
    card_number: Optional[str] = None
    expiry_date: Optional[str] = None
    cvv: Optional[str] = None
