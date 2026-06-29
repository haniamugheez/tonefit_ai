"""Cart management router for the ToneFit AI backend.

Exposes the `/cart` API surface for building a user's shopping cart prior to
checkout. Defines the inline request schema for cart additions and persists
cart line items (keyed by product and size) via the shared `Authentication`
core. Downstream, the payment module turns these cart rows into an order.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.security import get_current_user
from app import models
from pydantic import BaseModel

router = APIRouter(prefix="/cart", tags=["Cart Management"])


class CartItemCreate(BaseModel):
    """Request body for adding an item to the cart.

    `size` is retained so the frontend can drive AR virtual try-on sizing.
    """

    product_id: int
    size: str
    quantity: int


@router.post("/add")
async def add_to_cart(
    item: CartItemCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Add a product to the authenticated user's cart.

    Requires authentication. Validates that the product exists. If the same
    product/size line item already exists for the user, its quantity is
    incremented; otherwise a new cart row is created. Commits before returning.
    """
    product = (
        db.query(models.Product).filter(models.Product.id == item.product_id).first()
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found in our catalog.")

    # A line item is uniquely identified by (user, product, size); the same
    # product in a different size is tracked as a separate row.
    existing_item = (
        db.query(models.Cart)
        .filter(
            models.Cart.user_id == current_user.id,
            models.Cart.product_id == item.product_id,
            models.Cart.size == item.size,
        )
        .first()
    )

    if existing_item:
        existing_item.quantity += item.quantity
    else:
        new_cart_item = models.Cart(
            user_id=current_user.id,
            product_id=item.product_id,
            size=item.size,
            quantity=item.quantity,
        )
        db.add(new_cart_item)

    db.commit()
    return {"status": "Success", "message": "Item added to cart successfully!"}
