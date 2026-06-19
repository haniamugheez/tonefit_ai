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
from Authentication.database import get_db
from Authentication.auth import get_current_user
from Authentication import models
from pydantic import BaseModel

router = APIRouter(prefix="/payment", tags=["Payment & Checkout"])

class CheckoutDetails(BaseModel):
    delivery_address: str
    payment_method: str

@router.post("/checkout")
async def process_checkout(details: CheckoutDetails, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # 1. Fetch all items currently in the logged-in user's cart
    cart_items = db.query(models.Cart).filter(models.Cart.user_id == current_user.id).all()
    if not cart_items:
        raise HTTPException(status_code=400, detail="Checkout failed. Your cart is empty.")

    # 2. Generate the main parent Order entry (Captures shipping address and payment method)
    new_order = models.Order(
        user_id=current_user.id,
        delivery_address=details.delivery_address,
        payment_method=details.payment_method,
        status="Pending"
    )
    db.add(new_order)
    db.flush()  # This populates new_order.id instantly without finalizing the transaction yet

    # 3. Loop through cart items to verify inventory stock and migrate data to order line items
    for item in cart_items:
        variant = db.query(models.ProductVariant).filter(
            models.ProductVariant.product_id == item.product_id,
            models.ProductVariant.size == item.size
        ).first()
        
        # If the product variant doesn't exist or is out of stock, safely roll back the order creation
        if not variant or variant.stock < item.quantity:
            db.rollback()
            raise HTTPException(
                status_code=400, 
                detail=f"Stock verification failed for Product ID {item.product_id} in size {item.size}."
            )
        
        # Deduct the purchased quantity from active database inventory stock
        variant.stock -= item.quantity

        # Create transactional detailed child records linked directly to this Order ID
        order_item = models.OrderItems(
            order_id=new_order.id,
            product_id=item.product_id,
            size=item.size,
            quantity=item.quantity
        )
        db.add(order_item)

    # 4. Clear out the active session cart data for this user since the transaction is successful
    db.query(models.Cart).filter(models.Cart.user_id == current_user.id).delete()
    
    # 5. Commit all database transitions cleanly in a single secure step
    db.commit()

    return {
        "status": "Order Placed Successfully",
        "order_id": new_order.id,
        "message": f"Your order via {details.payment_method} has been confirmed and will be processed shortly!",
        "delivery_to": details.delivery_address
    }