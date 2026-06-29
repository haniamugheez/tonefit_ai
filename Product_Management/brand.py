"""Brands feature router and shared AWS S3 presigning utility for ToneFit AI.

This module powers the `/brands` API surface of the ToneFit AI fashion backend:
listing brands (with presigned cover images), listing a user's favorite brands,
listing products for a given brand, and toggling a brand favorite.

It also hosts the shared S3 helper :func:`generate_presigned_url`, which is
imported and reused across other feature modules (product, skintone, tryon) to
convert stored S3 object URLs into time-limited, signed download URLs. The boto3
S3 client and target bucket ("awstonefitai") are configured here from AWS_*
environment variables.
"""

import boto3
from botocore.exceptions import NoCredentialsError
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import List

from core.config import settings
from Authentication.database import get_db
from Authentication import models, schemas
from Authentication.auth import get_current_user




from core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/brands", tags=["brands"])

s3_client = boto3.client(
    's3',
    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    region_name=settings.AWS_REGION
)

BUCKET_NAME = "awstonefitai"


BUCKET_NAME = "awstonefitai"

def generate_presigned_url(s3_url: str) -> str:
    """Convert a stored S3 object URL into a time-limited signed download URL.

    Shared utility reused across the product, skintone, and tryon modules.
    Returns the input unchanged (or a placeholder image) when the value is empty
    or is not an S3 URL, and falls back to the original URL on any signing error.
    Generated links expire in 604800 seconds (7 days).
    """
    logger.debug("Processing URL: %s", s3_url)

    if not s3_url or "amazonaws.com/" not in s3_url:
        return s3_url or "https://via.placeholder.com/150"

    try:
        # Object key is everything after the "amazonaws.com/" host segment,
        # with any leading slash stripped (e.g. "Party_Wear/dress.jpg").
        object_key = s3_url.split("amazonaws.com/")[-1].lstrip('/')
        logger.debug("Extracted key: %s", object_key)

        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': BUCKET_NAME, 'Key': object_key},
            ExpiresIn=604800
        )
        logger.debug("Presigned URL generated")
        return presigned_url
    except Exception as e:
        logger.error("Error generating presigned URL: %s", e)
        return s3_url


@router.get("/", response_model=List[schemas.BrandResponse])
async def get_all_brands(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """List up to four brands derived from the products table (authenticated).

    Each brand uses the first available product per brand for its cover image,
    which is returned as a presigned S3 URL, and is flagged with the caller's
    favorite status. Requires a valid authenticated user.
    """
    sql_query = text("""
        SELECT p1.brand_name, p1.image_url, p1.name as product_name
        FROM products p1
        INNER JOIN (
            SELECT brand_name, MIN(id) as min_id
            FROM products
            WHERE brand_name IS NOT NULL
            GROUP BY brand_name
        ) p2 ON p1.id = p2.min_id
        LIMIT 4
    """)

    brand_rows = db.execute(sql_query).fetchall()

    fav_brand_ids = db.query(models.FavoriteBrand.brand_id).filter(
        models.FavoriteBrand.user_id == current_user.id
    ).all()
    fav_brand_ids = [f[0] for f in fav_brand_ids]

    result = []
    for row in brand_rows:
        b_name = row[0]
        raw_s3_url = row[1]

        secure_image_url = generate_presigned_url(raw_s3_url)

        # Brand id is derived from a hash of the brand name (known limitation,
        # kept consistent with the toggle-favorite handler).
        assigned_id = abs(hash(b_name)) % 10000

        brand_data = schemas.BrandResponse(
            id=assigned_id,
            name=b_name,
            description=f"Trending collection from {b_name}",
            image_url=secure_image_url,
            is_favorite=assigned_id in fav_brand_ids
        )
        result.append(brand_data)

    return result


@router.get("/favorites", response_model=List[schemas.BrandResponse])
async def get_favorite_brands(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """List the authenticated user's favorited brands.

    For each favorite, the brand's cover image is looked up from the products
    table and returned as a presigned S3 URL (falling back to a placeholder).
    Errors per entry, and globally, are swallowed so the endpoint degrades to a
    (possibly empty) list rather than failing the request.
    """
    try:
        fav_entries = db.query(models.FavoriteBrand).filter(
            models.FavoriteBrand.user_id == current_user.id
        ).all()

        result = []

        for entry in fav_entries:
            if entry.brand:
                try:
                    b_name = getattr(entry.brand, 'name', getattr(entry.brand, 'brand_name', 'Unknown'))

                    img_query = text("SELECT image_url FROM products WHERE brand_name = :b_name AND image_url IS NOT NULL LIMIT 1")
                    raw_url = db.execute(img_query, {"b_name": b_name}).scalar()

                    image_to_use = generate_presigned_url(raw_url) if raw_url else "https://via.placeholder.com/150"

                    brand_data = schemas.BrandResponse(
                        id=entry.brand.id,
                        name=b_name,
                        description=f"Your premium favorited brand {b_name}",
                        image_url=image_to_use,
                        is_favorite=True
                    )
                    result.append(brand_data)

                except Exception as e:
                    logger.error("Error processing favorite brand entry: %s", e)
                    continue

        return result

    except Exception as e:
        logger.error("Error listing favorite brands: %s", e)
        return []


@router.get("/{brand_name}/products")
async def get_products_by_brand(
    brand_name: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    """List all products for a given brand (authenticated).

    Each product's `image_url` is rewritten to a presigned S3 URL. Raises 404
    when the brand has no matching products.
    """
    query = text("SELECT * FROM products WHERE brand_name = :b_name")
    products = db.execute(query, {"b_name": brand_name}).fetchall()

    if not products:
        raise HTTPException(status_code=404, detail="No products found for this brand")

    result = []
    for row in products:
        product_dict = dict(row._mapping)
        product_dict['image_url'] = generate_presigned_url(product_dict.get('image_url', ''))
        result.append(product_dict)

    return result


@router.post("/{brand_name}/toggle-favorite")
async def toggle_favorite(brand_name: str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    """Toggle a brand's favorite state for the authenticated user.

    Validates that the brand exists in the products dataset (404 otherwise),
    lazily materializes a Brand row keyed by the hash-derived id, then adds or
    removes the corresponding FavoriteBrand entry and reports the new state.
    """
    check_product_sql = text("SELECT brand_name FROM products WHERE brand_name = :b_name LIMIT 1")
    product_exists = db.execute(check_product_sql, {"b_name": brand_name}).fetchone()

    if not product_exists:
        raise HTTPException(status_code=404, detail="Brand not found in products dataset")

    # Brand id is derived from a hash of the brand name (known limitation),
    # matching the id assignment used by get_all_brands.
    assigned_id = abs(hash(brand_name)) % 10000

    brand_in_db = db.query(models.Brand).filter(models.Brand.id == assigned_id).first()
    if not brand_in_db:
        if hasattr(models.Brand, 'brand_name'):
            new_brand_entry = models.Brand(id=assigned_id, brand_name=brand_name)
        else:
            new_brand_entry = models.Brand(id=assigned_id, name=brand_name)

        db.add(new_brand_entry)
        db.commit()

    existing_fav = db.query(models.FavoriteBrand).filter(
        models.FavoriteBrand.user_id == current_user.id,
        models.FavoriteBrand.brand_id == assigned_id
    ).first()

    if existing_fav:
        db.delete(existing_fav)
        db.commit()
        return {"message": f"Removed {brand_name} from favorites", "is_favorite": False}
    else:
        new_fav = models.FavoriteBrand(user_id=current_user.id, brand_id=assigned_id)
        db.add(new_fav)
        db.commit()
        return {"message": f"Added {brand_name} to favorites", "is_favorite": True}
