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

from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Float
from sqlalchemy.orm import relationship
from Authentication.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(50), nullable=True)
    last_name = Column(String(50), nullable=True)
    phone_number = Column(String(15), nullable=True)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=False) 
    profile_image = Column(String(255), nullable=True)
    is_deleted = Column(Boolean, default=False) 

    skin_analyses = relationship("SkinToneAnalysis", back_populates="owner")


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
    category = Column(String(50))
    color_hex = Column(String(10))
    image_url = Column(String(255))
    suitable_tone = Column(String(50))

    variants = relationship("ProductVariant", back_populates="product", cascade="all, delete-orphan")


class ProductVariant(Base):
    __tablename__ = "product_variants"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"))
    size = Column(String(10), nullable=False)
    stock = Column(Integer, default=0)
    price = Column(Float, nullable=False)

    product = relationship("Product", back_populates="variants")


class Cart(Base):
    __tablename__ = "cart"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"))
    size = Column(String(10), nullable=False)
    quantity = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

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