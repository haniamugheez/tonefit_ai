from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from Authentication.database import get_db
from Authentication import models

router = APIRouter(prefix="/products", tags=["Product Inventory"])

@router.get("/{product_id}/sizes")
async def get_product_sizes(product_id: int, db: Session = Depends(get_db)):
    # Database se variants (sizes aur stock) uthana
    variants = db.query(models.ProductVariant).filter(models.ProductVariant.product_id == product_id).all()
    
    if not variants:
        raise HTTPException(status_code=404, detail="Is product ke sizes available nahi hain.")
        
    return {
        "product_id": product_id,
        "variants": [
            {"size": v.size, "stock": v.stock, "price": v.price} for v in variants
        ]
    }