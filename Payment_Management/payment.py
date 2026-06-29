# from fastapi import APIRouter, Depends, HTTPException
# from sqlalchemy.orm import Session
# from Authentication.database import get_db
# from Authentication.auth import get_current_user
# from Authentication import models
# from pydantic import BaseModel

# router = APIRouter(prefix="/payment", tags=["Payment & Checkout"])

# class CheckoutDetails(BaseModel):
#     delivery_address: str
#     payment_method: str

# @router.post("/checkout")
# async def process_checkout(details: CheckoutDetails, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     # 1. Fetch user's cart items
#     cart_items = db.query(models.Cart).filter(models.Cart.user_id == current_user.id).all()
#     if not cart_items:
#         raise HTTPException(status_code=400, detail="Your cart is empty.")

#     # 2. Loop through items to check stock levels
#     for item in cart_items:
#         variant = db.query(models.ProductVariant).filter(
#             models.ProductVariant.product_id == item.product_id,
#             models.ProductVariant.size == item.size
#         ).first()
        
#         if not variant or variant.stock < item.quantity:
#             raise HTTPException(status_code=400, detail=f"Product ID {item.product_id} does not have the required size in stock.")
        
#         # 🔥 UPDATE STOCK (Deduct from Database)
#         variant.stock -= item.quantity

#     # 3. Clear the cart since the order is confirmed
#     db.query(models.Cart).filter(models.Cart.user_id == current_user.id).delete()
    
#     # 4. Save changes to DB
#     db.commit()

#     return {
#         "status": "Order Placed Successfully",
#         "message": f"Your order via {details.payment_method} has been confirmed and will be delivered shortly!",
#         "delivery_to": details.delivery_address
#     }


from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from Authentication.database import get_db
from Authentication.auth import get_current_user
from Authentication import models
from pydantic import BaseModel
from datetime import datetime
import stripe

router = APIRouter(prefix="/payment", tags=["Payment & Checkout"])

# =====================================================================
# PYDANTIC SCHEMAS
# =====================================================================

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


# =====================================================================
# 1. PROCESS CHECKOUT ✅ FIXED
# =====================================================================
@router.post("/checkout")
async def process_checkout(
    details: CheckoutDetails,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    # i. Cart items fetch karo
    cart_items = db.query(models.Cart).filter(
        models.Cart.user_id == current_user.id
    ).all()

    if not cart_items:
        raise HTTPException(status_code=400, detail="Checkout failed. Your cart is empty.")

    # ii. Card validation
    if details.payment_method == "Debit/Credit Card":
        if not details.card_number or not details.expiry_date or not details.cvv:
            raise HTTPException(
                status_code=400,
                detail="Please fill in all card details."
            )

    # ✅ FIX 1: Pehle total calculate karo
    total_amount = 0
    cart_with_products = []

    for item in cart_items:
        product_details = db.query(models.Product).filter(
            models.Product.id == item.product_id
        ).first()

        if not product_details:
            raise HTTPException(
                status_code=404,
                detail=f"Product ID {item.product_id} not found."
            )

        # ✅ String se float banao (comma remove karo)
        clean_price = float(str(product_details.price).replace(',', '').strip())
        item_subtotal = clean_price * item.quantity
        total_amount += item_subtotal
        cart_with_products.append((item, product_details, item_subtotal, clean_price))

    # ✅ FIX 2: Order mein total_amount save karo
    new_order = models.Order(
        user_id=current_user.id,
        delivery_address=details.delivery_address,
        payment_method=details.payment_method,
        status="Pending",
        total_amount=total_amount
    )
    db.add(new_order)
    db.flush()

    # ✅ FIX 3: Har item ka subtotal bhi save karo
    for item, product_details, item_subtotal, clean_price in cart_with_products:
        order_item = models.OrderItems(
            order_id=new_order.id,
            product_id=item.product_id,
            size=item.size,
            quantity=item.quantity,
            price=clean_price,       # ✅ Clean float price
            subtotal=item_subtotal,  # ✅ Sahi subtotal
            main_category=product_details.main_category,
            sub_category=product_details.sub_category,
            brand_name=product_details.brand_name
        )
        db.add(order_item)

        # Notification
        is_rec = getattr(product_details, 'is_recommended', False)
        if is_rec:
            notif_msg = f"Your recommended item from {product_details.brand_name} is successfully purchased!"
            notif_title = "Recommended Product Purchased ✨"
        else:
            notif_msg = f"{product_details.brand_name} product successfully purchased!"
            notif_title = "Order Placed Successfully 🛍️"

        new_notification = models.Notification(
            user_id=current_user.id,
            title=notif_title,
            message=notif_msg,
            is_read=False
        )
        db.add(new_notification)

    # Cart clear karo
    db.query(models.Cart).filter(models.Cart.user_id == current_user.id).delete()
    db.commit()

    return {
        "status": "Order Placed Successfully",
        "order_id": new_order.id,
        "total_amount": total_amount,
        "message": f"Your order via {details.payment_method} has been confirmed!",
        "delivery_to": details.delivery_address
    }


# =====================================================================
# 2. NOTIFICATIONS
# =====================================================================
@router.get("/notifications")
async def get_user_notifications(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    notifications = db.query(models.Notification).filter(
        models.Notification.user_id == current_user.id
    ).order_by(models.Notification.created_at.desc()).all()

    return notifications


@router.put("/notifications/read-all")
async def mark_all_notifications_as_read(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    db.query(models.Notification).filter(
        models.Notification.user_id == current_user.id,
        models.Notification.is_read == False
    ).update({"is_read": True}, synchronize_session=False)

    db.commit()
    return {"status": "Success", "message": "All notifications marked as read"}


# =====================================================================
# 3. ADDRESS MANAGEMENT
# =====================================================================
@router.post("/address")
async def add_delivery_address(
    address_data: AddressCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    new_address = models.UserAddress(
        user_id=current_user.id,
        **address_data.dict()
    )
    db.add(new_address)
    db.commit()
    db.refresh(new_address)
    return {"status": "Address Saved", "address": new_address}


@router.get("/addresses")
async def get_saved_addresses(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    addresses = db.query(models.UserAddress).filter(
        models.UserAddress.user_id == current_user.id
    ).all()
    return addresses


# =====================================================================
# 4. ORDER HISTORY ✅ FIXED
# =====================================================================
# @router.get("/my-orders")
# async def get_my_orders(
#     status: str,
#     db: Session = Depends(get_db),
#     current_user: models.User = Depends(get_current_user)
# ):
#     orders = db.query(models.Order).filter(
#         models.Order.user_id == current_user.id,
#         models.Order.status == status
#     ).all()

#     result = []
#     for order in orders:
#         items_list = []
#         for item in order.items:
#             items_list.append({
#                 "product_id": item.product_id,
#                 "quantity": item.quantity,
#                 "price": item.price,
#                 "subtotal": item.subtotal  # ✅ Ab sahi value aayegi
#             })

#         result.append({
#             "order_id": order.id,
#             "total_amount": order.total_amount,  # ✅ Ab sahi value aayegi
#             "delivery_address": order.delivery_address,
#             "payment_method": order.payment_method,
#             "status": order.status,
#             "created_at": order.created_at,
#             "items": items_list
#         })
#     return result

@router.get("/my-orders")
async def get_my_orders(
    status: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    orders = db.query(models.Order).filter(
        models.Order.user_id == current_user.id,
        models.Order.status == status
    ).all()

    result = []
    for order in orders:
        items_list = []
        order_total = 0  # Fresh calculate karenge

        for item in order.items:
            # ✅ Seedha products table se sahi price lo
            product = db.query(models.Product).filter(
                models.Product.id == item.product_id
            ).first()

            # Price string se number banao (comma remove karo)
            if product:
                clean_price = float(str(product.price).replace(',', ''))
            else:
                clean_price = 0.0

            item_subtotal = clean_price * item.quantity
            order_total += item_subtotal

            items_list.append({
                "product_id": item.product_id,
                "quantity": item.quantity,
                "price": clean_price,        # ✅ Sahi price
                "subtotal": item_subtotal    # ✅ Sahi subtotal
            })

        result.append({
            "order_id": order.id,
            "total_amount": order_total,     # ✅ Sahi total
            "delivery_address": order.delivery_address,
            "payment_method": order.payment_method,
            "status": order.status,
            "created_at": order.created_at,
            "items": items_list
        })
    return result


# =====================================================================
# 5. UPDATE ORDER STATUS
# =====================================================================
@router.put("/{order_id}/status")
async def update_order_status(
    order_id: int,
    new_status: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    order = db.query(models.Order).filter(
        models.Order.id == order_id
    ).first()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")

    order.status = new_status
    db.commit()
    return {"message": f"Order status changed to {new_status}."}


# =====================================================================
# 6. SUBMIT REVIEW
# =====================================================================
@router.post("/submit-review", operation_id="submit_product_review_custom")
async def submit_product_review(
    review: ReviewCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    new_review = models.ProductReview(
        user_id=current_user.id,
        rating=review.rating,
        comment=review.comment
    )
    db.add(new_review)
    db.commit()
    return {"status": "Review Submitted", "message": "Thank you for your feedback!"}


# =====================================================================
# 7. CREATE PAYMENT INTENT (Stripe)
# =====================================================================
@router.post("/create-intent")
async def create_payment_intent(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    cart_items = db.query(models.Cart).filter(
        models.Cart.user_id == current_user.id
    ).all()

    if not cart_items:
        raise HTTPException(status_code=400, detail="Cart is empty")

    total_amount = 0
    for item in cart_items:
        product = db.query(models.Product).filter(
            models.Product.id == item.product_id
        ).first()
        if product:
            total_amount += (product.price * item.quantity)

    amount_in_paisa = int(total_amount * 100)

    try:
        intent = stripe.PaymentIntent.create(
            amount=amount_in_paisa,
            currency='pkr',
            automatic_payment_methods={"enabled": True},
        )
        return {"client_secret": intent.client_secret}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))