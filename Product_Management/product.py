"""Product inventory router for the ToneFit AI backend.

Exposes the `/products` API surface used to browse the catalog: listing
products (with presigned S3 image URLs) and retrieving the available sizes for
a given product. Shared infrastructure (database session, ORM models, the JWT
auth dependency, and the S3 presigning helper) is imported from the core
`Authentication` and `Product_Management.brand` modules.
"""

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


@router.get("/all-products")
async def get_all_products(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """List up to 50 catalog products (authenticated).

    Each product's stored image URL is converted to a presigned S3 URL before
    being returned. Requires a valid authenticated user.
    """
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


# Declared after the static "/all-products" route so the dynamic path segment
# does not shadow it during route matching.
@router.get("/{product_id}/sizes")
async def get_product_sizes(
    product_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """Return a product's name, base price, and the catalog's standard sizes.

    Requires a valid authenticated user. Raises 404 if the product is unknown.
    """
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
