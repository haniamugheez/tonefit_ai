from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from Authentication.database import get_db
from Authentication.auth import get_current_user
from Authentication import models
from pydantic import BaseModel

router = APIRouter(prefix="/cart", tags=["Cart Management"])

class CartItemCreate(BaseModel):
    product_id: int
    size: str
    quantity: int

@router.post("/add")
async def add_to_cart(item: CartItemCreate, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    # 1. Check if the product variant (size) and stock are available
    variant = db.query(models.ProductVariant).filter(
        models.ProductVariant.product_id == item.product_id,
        models.ProductVariant.size == item.size
    ).first()
    
    if not variant or variant.stock < item.quantity:
        raise HTTPException(status_code=400, detail="Required size or stock not available.")

    # 2. Check if the user has already added this item to the cart; if so, increase the quantity
    existing_item = db.query(models.Cart).filter(
        models.Cart.user_id == current_user.id,
        models.Cart.product_id == item.product_id,
        models.Cart.size == item.size
    ).first()

    if existing_item:
        existing_item.quantity += item.quantity
    else:
        # Add a new item to the cart
        new_cart_item = models.Cart(
            user_id=current_user.id,
            product_id=item.product_id,
            size=item.size,
            quantity=item.quantity
        )
        db.add(new_cart_item)
        
    db.commit()
    return {"status": "Success", "message": "Item added to cart successfully!"}