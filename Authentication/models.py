# from sqlalchemy import Column, Integer, String
# from database import Base

# class User(Base):
#     __tablename__ = "users"
#     id = Column(Integer, primary_key=True, index=True)
#     #username = Column(String(50), unique=True, index=True, nullable=False)
#     first_name = Column(String(50), nullable=True)
#     last_name = Column(String(50), nullable=True)
#     #phone_number = Column(String(15),+92, nullable=True)
#     phone_number = Column(String(15), nullable=True)
#     email = Column(String(100), unique=True, index=True, nullable=False)
#     password = Column(String(255), nullable=False)

# ----------------- FINAL MODELS LOGIC -----------------

from sqlalchemy import Column, Integer, String, Boolean
from Authentication.database import Base
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from .database import Base
from datetime import datetime

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(50), nullable=True)
    last_name = Column(String(50), nullable=True)
    phone_number = Column(String(15), nullable=True)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    skin_analyses = relationship("SkinToneAnalysis", back_populates="owner")
    
    # --- Naye Columns ---
    # OTP verify hone tak user login nahi kar sakega
    is_active = Column(Boolean, default=False) 
    
    # Profile picture ka path store karne ke liye
    profile_image = Column(String(255), nullable=True)
    # Soft delete ke liye flag, delete hone ke baad bhi data rahega database mein, lekin login nahi kar sakta
    is_deleted = Column(Boolean, default=False) 

class SkinToneAnalysis(Base):
    __tablename__ = "skin_tone_analysis"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    detected_tone = Column(String(50))
    hex_code = Column(String(10))
    skin_image_path = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="skin_analyses")

class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100))
    category = Column(String(50)) # Wedding, Casual, Party
    color_hex = Column(String(10)) # #002366
    image_url = Column(String(255))
    suitable_tone = Column(String(50)) # Fair, Medium, Deep

    variants = relationship("ProductVariant", back_populates="product", cascade="all, delete-orphan")

class ProductVariant(Base):
    __tablename__ = "product_variants"

    id = Column(Integer, primary_key=True, index=True)
    
    # ForeignKey jo bataye gi ke yeh size kis product ka hai
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"))
    
    size = Column(String(10), nullable=False)  # S, M, L, XL
    stock = Column(Integer, default=0)         # Us size ka kitna stock para hai
    price = Column(Float, nullable=False)      # Agar different sizes ki price different ho (e.g. XL thoda mehanga ho)

    # Back relationship to Product
    product = relationship("Product", back_populates="variants")

class Cart(Base):
    __tablename__ = "cart"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"))
    size = Column(String(10), nullable=False)
    quantity = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User")
    product = relationship("Product")

class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    delivery_address = Column(String(255), nullable=False)
    payment_method = Column(String(50), nullable=False)
    status = Column(String(50), default="Pending")
    created_at = Column(DateTime, default=datetime.utcnow)

class OrderItems(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"))
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"))
    size = Column(String(10), nullable=False)
    quantity = Column(Integer, nullable=False)

class TryOnHistory(Base):
    __tablename__ = "tryon_history"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    tryon_image_url = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)

