# from fastapi import APIRouter, Depends, HTTPException
# from sqlalchemy.orm import Session
# from typing import List
# from Authentication.database import get_db
# from Authentication import models, schemas
# from Authentication.auth import get_current_user 

# router = APIRouter(prefix="/brands", tags=["Brand Management"])

# # 1. GET ALL BRANDS
# @router.get("/", response_model=List[schemas.BrandResponse])
# async def get_all_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     brands = db.query(models.Brand).all()
#     fav_brand_ids = db.query(models.FavoriteBrand.brand_id).filter(models.FavoriteBrand.user_id == current_user.id).all()
#     fav_brand_ids = [f[0] for f in fav_brand_ids]

#     result = []
#     for brand in brands:
#         brand_data = schemas.BrandResponse.from_attributes(brand)
#         brand_data.is_favorite = brand.id in fav_brand_ids
#         result.append(brand_data)
#     return result

# # 2. GET PRODUCTS BY BRAND (Option 1: Filter from your main product table)
# @router.get("/{brand_id}/products")
# async def get_products_by_brand(brand_id: int, db: Session = Depends(get_db)):
#     brand = db.query(models.Brand).filter(models.Brand.id == brand_id).first()
#     if not brand:
#         raise HTTPException(status_code=404, detail="Brand not found")
#     return db.query(models.Product).filter(models.Product.brand_name == brand.name).all()

# # 3. TOGGLE FAVORITE BRAND
# @router.post("/{brand_id}/toggle-favorite")
# async def toggle_favorite(brand_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     brand = db.query(models.Brand).filter(models.Brand.id == brand_id).first()
#     if not brand:
#         raise HTTPException(status_code=404, detail="Brand not found")

#     existing_fav = db.query(models.FavoriteBrand).filter(
#         models.FavoriteBrand.user_id == current_user.id, models.FavoriteBrand.brand_id == brand_id
#     ).first()

#     if existing_fav:
#         db.delete(existing_fav)
#         db.commit()
#         return {"message": "Removed from favorites", "is_favorite": False}
#     else:
#         new_fav = models.FavoriteBrand(user_id=current_user.id, brand_id=brand_id)
#         db.add(new_fav)
#         db.commit()
#         return {"message": "Added to favorites", "is_favorite": True}

# # 4. GET FAVORITE BRANDS LIST
# @router.get("/favorites", response_model=List[schemas.BrandResponse])
# async def get_favorite_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     fav_entries = db.query(models.FavoriteBrand).filter(models.FavoriteBrand.user_id == current_user.id).all()
#     result = []
#     for entry in fav_entries:
#         brand_data = schemas.BrandResponse.from_attributes(entry.brand)
#         brand_data.is_favorite = True
#         result.append(brand_data)
#     return result

# from fastapi import APIRouter, Depends, HTTPException
# from sqlalchemy.orm import Session
# from typing import List
# from Authentication.database import get_db
# from Authentication import models, schemas
# from Authentication.auth import get_current_user 

# router = APIRouter(prefix="/brands", tags=["Brand Management"])

# # 1. GET ALL BRANDS
# @router.get("/", response_model=List[schemas.BrandResponse])
# async def get_all_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     brands = db.query(models.Brand).all()
#     fav_brand_ids = db.query(models.FavoriteBrand.brand_id).filter(models.FavoriteBrand.user_id == current_user.id).all()
#     fav_brand_ids = [f[0] for f in fav_brand_ids]

#     result = []
#     for brand in brands:
#         brand_data = schemas.BrandResponse.from_attributes(brand)
#         brand_data.is_favorite = brand.id in fav_brand_ids
#         result.append(brand_data)
#     return result


# # 2. GET FAVORITE BRANDS LIST (Static route - isko oopar rakhna zaroori tha)
# @router.get("/favorites", response_model=List[schemas.BrandResponse])
# async def get_favorite_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     fav_entries = db.query(models.FavoriteBrand).filter(models.FavoriteBrand.user_id == current_user.id).all()
#     result = []
#     for entry in fav_entries:
#         if entry.brand:  # Check takay agar koi brand DB se delete ho chuka ho tou error na aaye
#             brand_data = schemas.BrandResponse.from_attributes(entry.brand)
#             brand_data.is_favorite = True
#             result.append(brand_data)
#     return result


# # 3. GET PRODUCTS BY BRAND (Dynamic route)
# @router.get("/{brand_id}/products")
# async def get_products_by_brand(brand_id: int, db: Session = Depends(get_db)):
#     brand = db.query(models.Brand).filter(models.Brand.id == brand_id).first()
#     if not brand:
#         raise HTTPException(status_code=404, detail="Brand not found")
#     return db.query(models.Product).filter(models.Product.brand_name == brand.name).all()


# # 4. TOGGLE FAVORITE BRAND
# @router.post("/{brand_id}/toggle-favorite")
# async def toggle_favorite(brand_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     brand = db.query(models.Brand).filter(models.Brand.id == brand_id).first()
#     if not brand:
#         raise HTTPException(status_code=404, detail="Brand not found")

#     existing_fav = db.query(models.FavoriteBrand).filter(
#         models.FavoriteBrand.user_id == current_user.id, 
#         models.FavoriteBrand.brand_id == brand_id
#     ).first()

#     if existing_fav:
#         db.delete(existing_fav)
#         db.commit()
#         return {"message": "Removed from favorites", "is_favorite": False}
#     else:
#         new_fav = models.FavoriteBrand(user_id=current_user.id, brand_id=brand_id)
#         db.add(new_fav)
#         db.commit()
#         return {"message": "Added to favorites", "is_favorite": True}

# from fastapi import APIRouter, Depends, HTTPException
# from sqlalchemy.orm import Session
# from typing import List
# from Authentication.database import get_db
# from Authentication import models, schemas
# from Authentication.auth import get_current_user 
# from database import get_db 
# from Product_Management.product import Product

# router = APIRouter(prefix="/brands", tags=["Brand Management"])

# # 1. GET ALL BRANDS (Sirf Pehle 4 Brands Return Karega)
# # @router.get("/", response_model=List[schemas.BrandResponse])
# # async def get_all_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
# #     # Humne yahan .limit(4) laga diya hai taake exact 4 brands frontend par jayein
# #     brands = db.query(models.Brand).limit(4).all()
    
# #     fav_brand_ids = db.query(models.FavoriteBrand.brand_id).filter(models.FavoriteBrand.user_id == current_user.id).all()
# #     fav_brand_ids = [f[0] for f in fav_brand_ids]

# #     result = []
# #     for brand in brands:
# #         brand_data = schemas.BrandResponse.from_attributes(brand)
# #         # Check matching ID mapping
# #         brand_data.is_favorite = brand.id in fav_brand_ids
# #         result.append(brand_data)
# #     return result

# # 1. GET ALL BRANDS (Explicit ORM Mapping to prevent Validation Errors)
# @router.get("/", response_model=List[schemas.BrandResponse])
# async def get_all_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     # Safely take the first 4 brands
#     brands = db.query(models.Brand).limit(4).all()
    
#     fav_brand_ids = db.query(models.FavoriteBrand.brand_id).filter(models.FavoriteBrand.user_id == current_user.id).all()
#     fav_brand_ids = [f[0] for f in fav_brand_ids]

#     result = []
#     for brand in brands:
#         # Pydantic validation bypass karne ke liye directly dict se map karein
#         # Agar schemas.BrandResponse mein field ka naam 'name' hai toh brand_name yahan assign ho jayega
#         brand_data = schemas.BrandResponse(
#             id=brand.id,
#             name=brand.brand_name,  # DB column 'brand_name' ko pydantic field 'name' se map kiya
#             is_favorite=brand.id in fav_brand_ids
#         )
#         result.append(brand_data)
        
#     return result

# # 2. GET FAVORITE BRANDS LIST
# @router.get("/favorites", response_model=List[schemas.BrandResponse])
# async def get_favorite_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     fav_entries = db.query(models.FavoriteBrand).filter(models.FavoriteBrand.user_id == current_user.id).all()
#     result = []
#     for entry in fav_entries:
#         if entry.brand:  
#             brand_data = schemas.BrandResponse.from_attributes(entry.brand)
#             brand_data.is_favorite = True
#             result.append(brand_data)
#     return result


# # 3. GET PRODUCTS BY BRAND (Fixed brand_name mapping issue)
# @router.get("/{brand_id}/products")
# async def get_products_by_brand(brand_id: int, db: Session = Depends(get_db)):
#     brand = db.query(models.Brand).filter(models.Brand.id == brand_id).first()
#     if not brand:
#         raise HTTPException(status_code=404, detail="Brand not found")
    
#     # FIX: brand.name ki jagah brand.brand_name use kiya hai jo DB se match karta hai
#     return db.query(models.Product).filter(models.Product.brand_name == brand.brand_name).all()


# # 4. TOGGLE FAVORITE BRAND
# @router.post("/{brand_id}/toggle-favorite")
# async def toggle_favorite(brand_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     brand = db.query(models.Brand).filter(models.Brand.id == brand_id).first()
#     if not brand:
#         raise HTTPException(status_code=404, detail="Brand not found")

#     existing_fav = db.query(models.FavoriteBrand).filter(
#         models.FavoriteBrand.user_id == current_user.id, 
#         models.FavoriteBrand.brand_id == brand_id
#     ).first()

#     if existing_fav:
#         db.delete(existing_fav)
#         db.commit()
#         return {"message": "Removed from favorites", "is_favorite": False}
#     else:
#         new_fav = models.FavoriteBrand(user_id=current_user.id, brand_id=brand_id)
#         db.add(new_fav)
#         db.commit()
#         return {"message": "Added to favorites", "is_favorite": True}

###### ---code----

# from fastapi import APIRouter, Depends, HTTPException
# from sqlalchemy.orm import Session
# from typing import List
# from Authentication.database import get_db
# from Authentication import models, schemas
# from Authentication.auth import get_current_user 
# from sqlalchemy import text

# router = APIRouter(prefix="/brands", tags=["Brand Management"])

# # 1. GET ALL BRANDS (Ab yeh direct Product dataset se unique brands uthayega)
# # @router.get("/", response_model=List[schemas.BrandResponse])
# # async def get_all_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    
    
# #     unique_brand_queries = db.query(product_module.Product.brand_name).distinct().limit(4).all()
 
# #     distinct_names = [b[0] for b in unique_brand_queries if b[0] is not None]
    
# #     fav_brand_ids = db.query(models.FavoriteBrand.brand_id).filter(models.FavoriteBrand.user_id == current_user.id).all()
# #     fav_brand_ids = [f[0] for f in fav_brand_ids]

# #     result = []
# #     for index, b_name in enumerate(distinct_names, start=1):
    
# #         brand_data = schemas.BrandResponse(
# #             id=index,  
# #             name=b_name,  
# #             is_favorite=index in fav_brand_ids  
# #         )
# #         result.append(brand_data)
        
# #     return result

# # --main code -- @router.get("/", response_model=List[schemas.BrandResponse])
# # async def get_all_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    
# #     # Direct database table se string query chalayein, models ka koi jhanjhat hi nahi
# #     query = text("SELECT DISTINCT brand_name FROM products LIMIT 4")
# #     unique_brand_queries = db.execute(query).fetchall()
    
# #     distinct_names = [b[0] for b in unique_brand_queries if b[0] is not None]
    
# #     fav_brand_ids = db.query(models.FavoriteBrand.brand_id).filter(models.FavoriteBrand.user_id == current_user.id).all()
# #     fav_brand_ids = [f[0] for f in fav_brand_ids]

# #     result = []
# #     for index, b_name in enumerate(distinct_names, start=1):
# #         brand_data = schemas.BrandResponse(
# #             id=index,  
# #             name=b_name,  
# #             is_favorite=index in fav_brand_ids  
# #         )
# #         result.append(brand_data)
        
# #     return result

# # 1. GET ALL BRANDS 
# @router.get("/", response_model=List[schemas.BrandResponse])
# async def get_all_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    
#     # STEP 1: Bina kisi class ko import kiye direct products table se query chalayen
#     # 'products' table ke 'brand_name' column se duplicate saaf karke top 4 brands nikalen
#     sql_query = text("SELECT DISTINCT brand_name FROM products WHERE brand_name IS NOT NULL LIMIT 4")
#     unique_brand_queries = db.execute(sql_query).fetchall()
    
#     # Data fetch karne ke baad flat clean list banayen
#     distinct_names = [b[0] for b in unique_brand_queries]
    
#     # STEP 2: User ke favorite brands ki keys fetch karein
#     fav_brand_ids = db.query(models.FavoriteBrand.brand_id).filter(models.FavoriteBrand.user_id == current_user.id).all()
#     fav_brand_ids = [f[0] for f in fav_brand_ids]

#     result = []
#     for b_name in distinct_names:
#         # Same unique integer generator taake toggle logic aur iski matching barabar rahe
#         assigned_id = abs(hash(b_name)) % 10000  
        
#         brand_data = schemas.BrandResponse(
#             id=assigned_id,  
#             name=b_name,  
#             is_favorite=assigned_id in fav_brand_ids  
#         )
#         result.append(brand_data)
        
#     return result

# # 2. GET FAVORITE BRANDS LIST
# @router.get("/favorites", response_model=List[schemas.BrandResponse])
# async def get_favorite_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     fav_entries = db.query(models.FavoriteBrand).filter(models.FavoriteBrand.user_id == current_user.id).all()
#     result = []
#     for entry in fav_entries:
#         if entry.brand:  
#             brand_data = schemas.BrandResponse.from_attributes(entry.brand)
#             brand_data.is_favorite = True
#             result.append(brand_data)
#     return result


# # 3. GET PRODUCTS BY BRAND (Ab yeh string brand_name directly match karega)
# @router.get("/{brand_name}/products")
# async def get_products_by_brand(brand_name: str, db: Session = Depends(get_db)):
#     # Ab id ki jagah direct string name se route check hoga taake Product table se filter ho sake
#     products = db.query(models.Product).filter(models.Product.brand_name == brand_name).all()
#     if not products:
#         raise HTTPException(status_code=404, detail="No products found for this brand")
    
#     return products


# # 4. TOGGLE FAVORITE BRAND
# # @router.post("/{brand_id}/toggle-favorite")
# # async def toggle_favorite(brand_id: int, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
# #     brand = db.query(models.Brand).filter(models.Brand.id == brand_id).first()
# #     if not brand:
# #         raise HTTPException(status_code=404, detail="Brand not found")

# #     existing_fav = db.query(models.FavoriteBrand).filter(
# #         models.FavoriteBrand.user_id == current_user.id, 
# #         models.FavoriteBrand.brand_id == brand_id
# #     ).first()

# #     if existing_fav:
# #         db.delete(existing_fav)
# #         db.commit()
# #         return {"message": "Removed from favorites", "is_favorite": False}
# #     else:
# #         new_fav = models.FavoriteBrand(user_id=current_user.id, brand_id=brand_id)
# #         db.add(new_fav)
# #         db.commit()
# #         return {"message": "Added to favorites", "is_favorite": True}

# # 4. TOGGLE FAVORITE BRAND (Fixed for Product table approach)
# # 4. TOGGLE FAVORITE BRAND (Raw SQL Approach to completely bypass ImportError)
# @router.post("/{brand_name}/toggle-favorite")
# async def toggle_favorite(brand_name: str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    
#     # STEP 1: Check karein ke yeh brand 'products' table mein exist karta hai ya nahi
#     check_query = text("SELECT brand_name FROM products WHERE brand_name = :b_name LIMIT 1")
#     brand_exists = db.execute(check_query, {"b_name": brand_name}).fetchone()
    
#     if not brand_exists:
#         raise HTTPException(status_code=404, detail="Brand not found in products dataset")

#     # STEP 2: Same unique integer generation logic jo GET route mein lagayi thi
#     assigned_id = abs(hash(brand_name)) % 10000

#     # STEP 3: Favorite table mein query chalayen (Yeh hamare models module se safe chalega)
#     existing_fav = db.query(models.FavoriteBrand).filter(
#         models.FavoriteBrand.user_id == current_user.id, 
#         models.FavoriteBrand.brand_id == assigned_id
#     ).first()

#     if existing_fav:
#         db.delete(existing_fav)
#         db.commit()
#         return {"message": f"Removed {brand_name} from favorites", "is_favorite": False}
#     else:
#         new_fav = models.FavoriteBrand(user_id=current_user.id, brand_id=assigned_id)
#         db.add(new_fav)
#         db.commit()
#         return {"message": f"Added {brand_name} to favorites", "is_favorite": True}

# from fastapi import APIRouter, Depends, HTTPException
# from sqlalchemy import text
# from sqlalchemy.orm import Session
# from typing import List
# from Authentication.database import get_db
# from Authentication import models, schemas
# from Authentication.auth import get_current_user 

# router = APIRouter(prefix="/brands", tags=["Brand Management"])


# # 1. GET ALL BRANDS (Ab image_url aur description products data se real aayegi)
# @router.get("/", response_model=List[schemas.BrandResponse])
# async def get_all_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    
#     # Advanced Raw SQL Query: Har unique brand ka pehla available product record uthayen 
#     # Taake hume us brand ki valid image_url aur product metadata mil sake
#     sql_query = text("""
#         SELECT p1.brand_name, p1.image_url, p1.name as product_name
#         FROM products p1
#         INNER JOIN (
#             SELECT brand_name, MIN(id) as min_id
#             FROM products
#             WHERE brand_name IS NOT NULL
#             GROUP BY brand_name
#         ) p2 ON p1.id = p2.min_id
#         LIMIT 4
#     """)
    
#     brand_rows = db.execute(sql_query).fetchall()
    
#     # User ke already favorited brand IDs database se nikalen
#     fav_brand_ids = db.query(models.FavoriteBrand.brand_id).filter(models.FavoriteBrand.user_id == current_user.id).all()
#     fav_brand_ids = [f[0] for f in fav_brand_ids]

#     result = []
#     for row in brand_rows:
#         b_name = row.brand_name
#         # Consistent unique integer hashing logic for mapping identifiers
#         assigned_id = abs(hash(b_name)) % 10000  
        
#         brand_data = schemas.BrandResponse(
#             id=assigned_id,  
#             name=b_name,  
#             description=f"Trending collection from {b_name}", # Default dynamic description
#             image_url=row.image_url if row.image_url else "https://via.placeholder.com/150", # Real image url from products
#             is_favorite=assigned_id in fav_brand_ids  
#         )
#         result.append(brand_data)
        
#     return result

# import boto3
# from botocore.exceptions import NoCredentialsError
# from fastapi import APIRouter, Depends
# from sqlalchemy import text
# from sqlalchemy.orm import Session
# from typing import List
# from Product_Management import schemas, models

import os
import boto3
from botocore.exceptions import NoCredentialsError
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import List

# Direct imports (since these files are in the same folder as brand.py)
# Purane relative imports ko hata dein aur ye use karein:
from Authentication.database import get_db
from Authentication import models, schemas
from Authentication.auth import get_current_user 




router = APIRouter(prefix="/brands", tags=["brands"])

s3_client = boto3.client(
    's3',
    aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
    aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    region_name=os.getenv("AWS_REGION", "eu-north-1")
)

BUCKET_NAME = "awstonefitai"

# def generate_presigned_url(s3_url: str) -> str:
#     """S3 full URL se key nikal kar 1 ghante ke liye signed URL banata hai"""
#     if not s3_url or "amazonaws.com/" not in s3_url:
#         return s3_url or "https://via.placeholder.com/150"
    
#     try:
#         # URL se object key extract karna (e.g., "Party_Wear/dress.jpg")
#         object_key = s3_url.split("amazonaws.com/")[-1]
        
#         # 3600 seconds (1 hour) ke liye temporary access link generate hoga
#         presigned_url = s3_client.generate_presigned_url(
#             'get_object',
#             Params={'Bucket': BUCKET_NAME, 'Key': object_key},
#             ExpiresIn=604800
#         )
#         return presigned_url
#     except Exception:
#         # Agar AWS keys ka koi maslah ho toh original URL hi bhej dein fallback ke liye
#         return s3_url


def generate_presigned_url(s3_url: str) -> str:
    # YE LINE ADD KAREIN
    print(f"DEBUG: Processing URL: {s3_url}") 
    
    if not s3_url or "amazonaws.com/" not in s3_url:
        return s3_url or "https://via.placeholder.com/150"
    
    try:
        object_key = s3_url.split("amazonaws.com/")[-1].lstrip('/')
        # YE LINE BHI ADD KAREIN
        print(f"DEBUG: Generated Key: {object_key}") 
        
        presigned_url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': BUCKET_NAME, 'Key': object_key},
            ExpiresIn=604800
        )
        return presigned_url
    except Exception as e:
        print(f"ERROR: {e}") # Agar error aaya toh yahan dikh jayega
        return s3_url

@router.get("/", response_model=List[schemas.BrandResponse])
async def get_all_brands(
    db: Session = Depends(get_db), 
    current_user: models.User = Depends(get_current_user)
):
    # Advanced Raw SQL Query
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
    
    # User ke favorited brands nikalen
    fav_brand_ids = db.query(models.FavoriteBrand.brand_id).filter(
        models.FavoriteBrand.user_id == current_user.id
    ).all()
    fav_brand_ids = [f[0] for f in fav_brand_ids]
    
    result = []
    for row in brand_rows:
        b_name = row[0]        # brand_name
        raw_s3_url = row[1]    # image_url (Jo 403 de raha tha)
        
        # Ab hum is private S3 URL ko signed URL mein convert karenge
        secure_image_url = generate_presigned_url(raw_s3_url)
        
        assigned_id = abs(hash(b_name)) % 10000
        
        brand_data = schemas.BrandResponse(
            id=assigned_id,
            name=b_name,
            description=f"Trending collection from {b_name}",
            image_url=secure_image_url,  # Ab yeh temporary working token wala link jayega
            is_favorite=assigned_id in fav_brand_ids
        )
        result.append(brand_data)
        
    return result


# 2. GET FAVORITE BRANDS list
# @router.get("/favorites", response_model=List[schemas.BrandResponse])
# async def get_favorite_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     fav_entries = db.query(models.FavoriteBrand).filter(models.FavoriteBrand.user_id == current_user.id).all()
#     result = []
    
#  # 2. GET FAVORITE BRANDS list
# @router.get("/favorites", response_model=List[schemas.BrandResponse])
# async def get_favorite_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     fav_entries = db.query(models.FavoriteBrand).filter(models.FavoriteBrand.user_id == current_user.id).all()
#     result = []
    
#     for entry in fav_entries:
#         if entry.brand:  
#             # Brand name extraction
#             b_name = getattr(entry.brand, 'name', getattr(entry.brand, 'brand_name', ''))
            
#             # Sahi tareeqay se image fetch karna (Har brand ke liye filter lagana zaroori hai)
#             img_query = text("SELECT image_url FROM products WHERE brand_name = :b_name AND image_url IS NOT NULL LIMIT 1")
#             img_row = db.execute(img_query, {"b_name": b_name}).fetchone()
            
#             # Agar image mili to wahi, warna placeholder
#             raw_url = img_row[0] if img_row else "https://via.placeholder.com/150"
            
#             # Presigned URL function call karein (jo aapne pehle banaya tha)
#             secure_image_url = generate_presigned_url(raw_url)

#             brand_data = schemas.BrandResponse(
#                 id=entry.brand.id,
#                 name=b_name,
#                 description=f"Your premium favorited brand {b_name}",
#                 image_url=secure_image_url,
#                 is_favorite=True
#             )
#             result.append(brand_data)
            
#     return result

# @router.get("/favorites", response_model=List[schemas.BrandResponse])
# async def get_favorite_brands(db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
#     fav_entries = db.query(models.FavoriteBrand).filter(models.FavoriteBrand.user_id == current_user.id).all()
#     result = []
    
#     for entry in fav_entries:
#         # Check: Kya relationship exist karti hai?
#         if entry.brand:
#             try:
#                 # Brand details
#                 b_name = getattr(entry.brand, 'name', getattr(entry.brand, 'brand_name', 'Unknown'))
#                 b_id = entry.brand.id
                
#                 # Image fetch karna
#                 img_query = text("SELECT image_url FROM products WHERE brand_name = :b_name AND image_url IS NOT NULL LIMIT 1")
#                 img_row = db.execute(img_query, {"b_name": b_name}).fetchone()
#                 raw_url = img_row[0] if img_row else "https://via.placeholder.com/150"
                
#                 secure_image_url = generate_presigned_url(raw_url)

#                 # Schema creation
#                 brand_data = schemas.BrandResponse(
#                     id=b_id,
#                     name=b_name,
#                     description=f"Your premium favorited brand {b_name}",
#                     image_url=secure_image_url,
#                     is_favorite=True
#                 )
#                 result.append(brand_data)
#             except Exception as e:
#                 print(f"Error processing brand entry: {e}")
#                 continue # Agar koi error aaye to sirf us entry ko skip kar dein, API crash na kare
#         else:
#             # Agar brand null hai to print kar ke check karein ke kaunsi ID masla kar rahi hai
#             print(f"Skipping entry: FavoriteBrand ID {entry.id} has no linked brand.")
            
#     return result
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from typing import List
from Authentication import schemas  # ya sirf 'import schemas'
from Authentication import models
import database# Apne imports check kar lein

router = APIRouter()

@router.get("/favorites", response_model=List[schemas.BrandResponse])
async def get_favorite_brands(
    db: Session = Depends(database.get_db), 
    current_user: models.User = Depends(get_current_user)
):
    try:
        # 1. Fetch favorites
        fav_entries = db.query(models.FavoriteBrand).filter(
            models.FavoriteBrand.user_id == current_user.id
        ).all()
        
        result = []
        
        # 2. Process entries
        for entry in fav_entries:
            if entry.brand:
                try:
                    # Brand Name extraction
                    b_name = getattr(entry.brand, 'name', getattr(entry.brand, 'brand_name', 'Unknown'))
                    
                    # Image URL extraction using scalar() for safety
                    img_query = text("SELECT image_url FROM products WHERE brand_name = :b_name AND image_url IS NOT NULL LIMIT 1")
                    raw_url = db.execute(img_query, {"b_name": b_name}).scalar()
                    
                    # Default image agar DB mein na mile
                    image_to_use = generate_presigned_url(raw_url) if raw_url else "https://via.placeholder.com/150"
                    
                    # Create object
                    brand_data = schemas.BrandResponse(
                        id=entry.brand.id,
                        name=b_name,
                        description=f"Your premium favorited brand {b_name}",
                        image_url=image_to_use,
                        is_favorite=True
                    )
                    result.append(brand_data)
                    
                except Exception as e:
                    print(f"Error in loop: {e}")
                    continue
        
        # 3. Agar kuch na mile toh empty list return hogi, jo ki valid hai
        return result

    except Exception as e:
        print(f"Global error in favorites: {e}")
        # Server error ke bajaye empty list bhej dein taake app crash na ho
        return []

# 3. GET PRODUCTS BY BRAND
@router.get("/{brand_name}/products")
async def get_products_by_brand(brand_name: str, db: Session = Depends(get_db)):
    query = text("SELECT * FROM products WHERE brand_name = :b_name")
    products = db.execute(query, {"b_name": brand_name}).fetchall()
    
    if not products:
        raise HTTPException(status_code=404, detail="No products found for this brand")
        
    return [dict(row._mapping) for row in products]


# 4. TOGGLE FAVORITE BRAND (Direct click from UI or cards seamlessly supported)
@router.post("/{brand_name}/toggle-favorite")
async def toggle_favorite(brand_name: str, db: Session = Depends(get_db), current_user: models.User = Depends(get_current_user)):
    check_product_sql = text("SELECT brand_name FROM products WHERE brand_name = :b_name LIMIT 1")
    product_exists = db.execute(check_product_sql, {"b_name": brand_name}).fetchone()
    
    if not product_exists:
        raise HTTPException(status_code=404, detail="Brand not found in products dataset")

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



