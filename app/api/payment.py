"""Payment, checkout, and orders router for the ToneFit AI backend.

This module exposes the `/payment` API surface that drives the post-cart
commerce flow of the application. Its responsibilities include:

- Checkout: turning the authenticated user's cart into a persisted Order
  and its OrderItems, computing monetary totals, emitting purchase
  Notifications, and clearing the cart.
- Notifications: listing a user's notifications and marking them all read.
- Delivery addresses: creating and listing a user's saved addresses.
- Order history: returning a user's orders filtered by status, with
  per-item and order-level totals recomputed from current product prices.
- Order status: updating the status of an existing order.
- Reviews: submitting a product review.
- Stripe: creating a PaymentIntent for the current cart total.

Shared infrastructure (database session, authentication dependency, and
ORM models) is imported from the `Authentication` core package. A few
request schemas are defined inline as Pydantic models.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.db.session import get_db
from app.core.security import get_current_user
from app import models
from pydantic import BaseModel
from datetime import datetime
import stripe

router = APIRouter(prefix="/payment", tags=["Payment & Checkout"])


class CheckoutDetails(BaseModel):
    delivery_address: str
    payment_method: str
    card_number: Optional[str] = None
    expiry_date: Optional[str] = None
    cvv: Optional[str] = None


class AddressCreate(BaseModel):
    full_name: str
    phone_number: str
    province: str
    city: str
    area_code: Optional[str] = None
    complete_address: str
    label: str = "Home"


class ReviewCreate(BaseModel):
    brand_name: str
    rating: int
    comment: Optional[str] = None


@router.post("/checkout")
async def process_checkout(
    details: CheckoutDetails,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Convert the authenticated user's cart into a confirmed order.

    Requires authentication. Validates that the cart is non-empty and,
    for card payments, that all card fields are provided. Computes the
    order total from product prices, persists an Order and its OrderItems,
    emits a purchase Notification per item, clears the cart, and commits.

    Returns the new order id, computed total, and a confirmation message.
    """
    cart_items = (
        db.query(models.Cart).filter(models.Cart.user_id == current_user.id).all()
    )

    if not cart_items:
        raise HTTPException(
            status_code=400, detail="Checkout failed. Your cart is empty."
        )

    if details.payment_method == "Debit/Credit Card":
        if not details.card_number or not details.expiry_date or not details.cvv:
            raise HTTPException(
                status_code=400, detail="Please fill in all card details."
            )

    # Compute the order total up front so it can be persisted on the Order
    # row alongside the individual line items below.
    total_amount = 0
    cart_with_products = []

    for item in cart_items:
        product_details = (
            db.query(models.Product)
            .filter(models.Product.id == item.product_id)
            .first()
        )

        if not product_details:
            raise HTTPException(
                status_code=404, detail=f"Product ID {item.product_id} not found."
            )

        # Product prices may be stored as comma-formatted strings (e.g.
        # "1,299"); strip the thousands separators before converting to float.
        clean_price = float(str(product_details.price).replace(",", "").strip())
        item_subtotal = clean_price * item.quantity
        total_amount += item_subtotal
        cart_with_products.append((item, product_details, item_subtotal, clean_price))

    new_order = models.Order(
        user_id=current_user.id,
        delivery_address=details.delivery_address,
        payment_method=details.payment_method,
        status="Pending",
        total_amount=total_amount,
    )
    db.add(new_order)
    db.flush()

    for item, product_details, item_subtotal, clean_price in cart_with_products:
        order_item = models.OrderItems(
            order_id=new_order.id,
            product_id=item.product_id,
            size=item.size,
            quantity=item.quantity,
            price=clean_price,
            subtotal=item_subtotal,
            main_category=product_details.main_category,
            sub_category=product_details.sub_category,
            brand_name=product_details.brand_name,
        )
        db.add(order_item)

        # Tailor the notification copy for AI-recommended products.
        is_rec = getattr(product_details, "is_recommended", False)
        if is_rec:
            notif_msg = f"Your recommended item from {product_details.brand_name} is successfully purchased!"
            notif_title = "Recommended Product Purchased ✨"
        else:
            notif_msg = f"{product_details.brand_name} product successfully purchased!"
            notif_title = "Order Placed Successfully 🛍️"

        new_notification = models.Notification(
            user_id=current_user.id, title=notif_title, message=notif_msg, is_read=False
        )
        db.add(new_notification)

    db.query(models.Cart).filter(models.Cart.user_id == current_user.id).delete()
    db.commit()

    return {
        "status": "Order Placed Successfully",
        "order_id": new_order.id,
        "total_amount": total_amount,
        "message": f"Your order via {details.payment_method} has been confirmed!",
        "delivery_to": details.delivery_address,
    }


@router.get("/notifications")
async def get_user_notifications(
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    """Return the authenticated user's notifications, newest first.

    Requires authentication. Read-only.
    """
    notifications = (
        db.query(models.Notification)
        .filter(models.Notification.user_id == current_user.id)
        .order_by(models.Notification.created_at.desc())
        .all()
    )

    return notifications


@router.put("/notifications/read-all")
async def mark_all_notifications_as_read(
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    """Mark all of the authenticated user's unread notifications as read.

    Requires authentication. Performs a bulk update and commits.
    """
    db.query(models.Notification).filter(
        models.Notification.user_id == current_user.id,
        models.Notification.is_read == False,
    ).update({"is_read": True}, synchronize_session=False)

    db.commit()
    return {"status": "Success", "message": "All notifications marked as read"}


@router.post("/address")
async def add_delivery_address(
    address_data: AddressCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Create and persist a new delivery address for the authenticated user.

    Requires authentication. Commits the new address and returns it.
    """
    new_address = models.UserAddress(user_id=current_user.id, **address_data.dict())
    db.add(new_address)
    db.commit()
    db.refresh(new_address)
    return {"status": "Address Saved", "address": new_address}


@router.get("/addresses")
async def get_saved_addresses(
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    """Return all saved delivery addresses for the authenticated user.

    Requires authentication. Read-only.
    """
    addresses = (
        db.query(models.UserAddress)
        .filter(models.UserAddress.user_id == current_user.id)
        .all()
    )
    return addresses


@router.get("/my-orders")
async def get_my_orders(
    status: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Return the authenticated user's orders filtered by status.

    Requires authentication. Read-only. Per-item prices and totals are
    recomputed from the current product prices rather than trusting the
    values stored on the order, so the response reflects up-to-date pricing.
    """
    orders = (
        db.query(models.Order)
        .filter(models.Order.user_id == current_user.id, models.Order.status == status)
        .all()
    )

    result = []
    for order in orders:
        items_list = []
        # Recompute the order total from live product prices below.
        order_total = 0

        for item in order.items:
            product = (
                db.query(models.Product)
                .filter(models.Product.id == item.product_id)
                .first()
            )

            # Product prices may be comma-formatted strings; strip separators
            # before converting to float. Missing products fall back to 0.
            if product:
                clean_price = float(str(product.price).replace(",", ""))
            else:
                clean_price = 0.0

            item_subtotal = clean_price * item.quantity
            order_total += item_subtotal

            items_list.append(
                {
                    "product_id": item.product_id,
                    "quantity": item.quantity,
                    "price": clean_price,
                    "subtotal": item_subtotal,
                }
            )

        result.append(
            {
                "order_id": order.id,
                "total_amount": order_total,
                "delivery_address": order.delivery_address,
                "payment_method": order.payment_method,
                "status": order.status,
                "created_at": order.created_at,
                "items": items_list,
            }
        )
    return result


@router.put("/{order_id}/status")
async def update_order_status(
    order_id: int,
    new_status: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Update the status of an existing order by id.

    Requires authentication. Raises 404 if the order does not exist;
    otherwise sets the new status and commits.
    """
    order = db.query(models.Order).filter(models.Order.id == order_id).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")

    order.status = new_status
    db.commit()
    return {"message": f"Order status changed to {new_status}."}


@router.post("/submit-review", operation_id="submit_product_review_custom")
async def submit_product_review(
    review: ReviewCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Persist a product review submitted by the authenticated user.

    Requires authentication. Commits the new review and returns a
    confirmation message.
    """
    new_review = models.ProductReview(
        user_id=current_user.id, rating=review.rating, comment=review.comment
    )
    db.add(new_review)
    db.commit()
    return {"status": "Review Submitted", "message": "Thank you for your feedback!"}


@router.post("/create-intent")
async def create_payment_intent(
    db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)
):
    """Create a Stripe PaymentIntent for the authenticated user's cart total.

    Requires authentication. Validates that the cart is non-empty, sums the
    cart total from product prices, and creates a PaymentIntent in PKR.
    Returns the PaymentIntent client secret for the frontend to confirm.
    """
    cart_items = (
        db.query(models.Cart).filter(models.Cart.user_id == current_user.id).all()
    )

    if not cart_items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    total_amount = 0
    for item in cart_items:
        product = (
            db.query(models.Product)
            .filter(models.Product.id == item.product_id)
            .first()
        )
        if product:
            total_amount += product.price * item.quantity

    # Stripe expects the amount in the currency's smallest unit (paisa for PKR).
    amount_in_paisa = int(total_amount * 100)

    try:
        intent = stripe.PaymentIntent.create(
            amount=amount_in_paisa,
            currency="pkr",
            automatic_payment_methods={"enabled": True},
        )
        return {"client_secret": intent.client_secret}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
