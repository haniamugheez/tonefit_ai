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
    # 1. Logged-in user ki cart se saari items nikalhein
    cart_items = db.query(models.Cart).filter(models.Cart.user_id == current_user.id).all()
    if not cart_items:
        raise HTTPException(status_code=400, detail="Checkout failed. Your cart is empty.")

    # 2. Main Order generate karein (Address aur Payment Method save karne ke liye)
    new_order = models.Order(
        user_id=current_user.id,
        delivery_address=details.delivery_address,
        payment_method=details.payment_method,
        status="Pending"
    )
    db.add(new_order)
    db.flush()  # Isse new_order.id instantly generate ho jayegi loop ke liye

    # 3. Cart items par loop chala kar direct product details map karein (No Variants, No Stock check!)
    for item in cart_items:
        product_details = db.query(models.Product).filter(models.Product.id == item.product_id).first()
        
        if not product_details:
            db.rollback()
            raise HTTPException(
                status_code=404, 
                detail=f"Product ID {item.product_id} not found in our catalog."
            )

        # OrderItems history table mein data insert karein (Selected size ke sath jo AR ke liye chahiye)
        order_item = models.OrderItems(
            order_id=new_order.id,
            product_id=item.product_id,
            size=item.size,  # Flutter se aaya hua size direct save ho raha hai
            quantity=item.quantity,
            
            # Direct product table se details ka snapshot le rahe hain
            price=product_details.price,
            main_category=product_details.main_category,
            sub_category=product_details.sub_category,
            brand_name=product_details.brand_name
        )
        db.add(order_item)

    # 4. Successful transaction ke baad active user ki cart khali kar dein
    db.query(models.Cart).filter(models.Cart.user_id == current_user.id).delete()
    
    # 5. Saara data database mein permanently commit (save) karein
    db.commit()

    return {
        "status": "Order Placed Successfully",
        "order_id": new_order.id,
        "message": f"Your order via {details.payment_method} has been confirmed and will be processed shortly!",
        "delivery_to": details.delivery_address
    }