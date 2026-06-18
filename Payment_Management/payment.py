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
    # 1. Fetch user's cart items
    cart_items = db.query(models.Cart).filter(models.Cart.user_id == current_user.id).all()
    if not cart_items:
        raise HTTPException(status_code=400, detail="Your cart is empty.")

    # 2. Loop through items to check stock levels
    for item in cart_items:
        variant = db.query(models.ProductVariant).filter(
            models.ProductVariant.product_id == item.product_id,
            models.ProductVariant.size == item.size
        ).first()
        
        if not variant or variant.stock < item.quantity:
            raise HTTPException(status_code=400, detail=f"Product ID {item.product_id} does not have the required size in stock.")
        
        # 🔥 UPDATE STOCK (Deduct from Database)
        variant.stock -= item.quantity

    # 3. Clear the cart since the order is confirmed
    db.query(models.Cart).filter(models.Cart.user_id == current_user.id).delete()
    
    # 4. Save changes to DB
    db.commit()

    return {
        "status": "Order Placed Successfully",
        "message": f"Your order via {details.payment_method} has been confirmed and will be delivered shortly!",
        "delivery_to": details.delivery_address
    }