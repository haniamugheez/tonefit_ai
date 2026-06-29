import re
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import text  
from Authentication.database import get_db
from Authentication import models
import csv
from Product_Management.brand import  generate_presigned_url
from Authentication.auth import get_current_user

router = APIRouter(prefix="/products", tags=["Product Inventory"])

# ✅ ALL-PRODUCTS BILKUL PEHLE
@router.get("/all-products")
async def get_all_products(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    sql_query = text("""
        SELECT id, name, image_url, sub_category, main_category, brand_name, price
        FROM products
        LIMIT 50
    """)
    rows = db.execute(sql_query).fetchall()
    result = []
    for row in rows:
        result.append({
            "id": row[0],
            "name": row[1],
            "image_url": generate_presigned_url(row[2]),
            "sub_category": row[3],
            "main_category": row[4],
            "brand_name": row[5],
            "price": row[6]
        })
    return result


# ✅ DYNAMIC ROUTE BAAD MEIN
@router.get("/{product_id}/sizes")
async def get_product_sizes(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    product = db.query(models.Product).filter(
        models.Product.id == product_id
    ).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    return {
        "product_id": product_id,
        "product_name": product.name,
        "base_price": product.price,
        "available_sizes": ["S", "M", "L", "XL"]
    }