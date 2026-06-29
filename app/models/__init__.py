"""Central ORM schema for the ToneFit AI backend.

This module defines the complete relational data model for the application on a
single SQLAlchemy declarative ``Base``. Every class here maps to a MySQL table
and, together with the foreign keys and relationships declared between them,
forms the persistence layer shared across the entire service (authentication,
skin-tone analysis, catalog, cart, checkout, reviews, notifications and
virtual try-on).

The ``User`` entity is the hub of the schema: most other tables reference it
via a ``user_id`` foreign key. Catalog data (``Product``, ``Brand``) is
referenced by transactional tables (``Cart``, ``Order``/``OrderItems``,
``ProductReview``, ``TryOnHistory``).
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Float
from sqlalchemy.orm import relationship
from app.db.session import Base


class User(Base):
    """Application user account and the root of the schema.

    Holds identity, credentials and account lifecycle state. One user has many
    ``SkinToneAnalysis`` records and is referenced by carts, orders, addresses,
    favorite brands, reviews, notifications and try-on history.
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(50), nullable=True)
    last_name = Column(String(50), nullable=True)
    phone_number = Column(String(15), nullable=True)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=False)
    profile_image = Column(String(255), nullable=True)
    # Soft-delete flag: deactivated accounts are retained, not physically removed.
    is_deleted = Column(Boolean, default=False)
    otp_code = Column(String(6), nullable=True)
    otp_expires_at = Column(DateTime, nullable=True)
    # Timestamp of the last OTP send, used to enforce resend rate limits.
    last_otp_sent_at = Column(DateTime, nullable=True)

    skin_analyses = relationship("SkinToneAnalysis", back_populates="owner")


class SkinToneAnalysis(Base):
    """Result of an AI skin-tone detection run for a user.

    Many analyses belong to one ``User`` (``owner``).
    """

    __tablename__ = "skin_tone_analysis"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    detected_tone = Column(String(50))
    hex_code = Column(String(10))
    skin_image_path = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="skin_analyses")


class Product(Base):
    """Catalog item available for browsing, cart, purchase and try-on.

    Referenced by ``Cart``, ``OrderItems``, ``ProductReview`` and
    ``TryOnHistory``.
    """

    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100))
    image_url = Column(String(255))
    sub_category = Column(String(100), nullable=True)
    main_category = Column(String(100), nullable=True)
    brand_name = Column(String(100), nullable=True)
    price = Column(String(100), nullable=False, default="0")
    # Detected dominant colour, populated by scripts/import_catalog.py and used
    # by the recommendation engine to rank tone-flattering items first.
    primary_color = Column(String(50), nullable=True)
    color_hex = Column(String(10), nullable=True)


class Cart(Base):
    """A user's pending cart line for a specific product and size.

    Each row links one ``User`` to one ``Product``; both are removed on cascade
    when the parent record is deleted.
    """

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
    """A placed order header for a user.

    One order has many ``OrderItems`` (cascade delete-orphan). Captures delivery
    and payment details plus the aggregated order total.
    """

    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    delivery_address = Column(String(255), nullable=False)
    payment_method = Column(String(50), nullable=False)
    status = Column(String(50), default="Pending")
    created_at = Column(DateTime, default=datetime.utcnow)

    total_amount = Column(Float, default=0.0)

    user = relationship("User")
    items = relationship(
        "OrderItems", back_populates="order", cascade="all, delete-orphan"
    )


class OrderItems(Base):
    """A single line item within an ``Order``.

    Many items belong to one ``Order`` and reference one ``Product``. Product
    attributes are snapshotted at purchase time so historical orders remain
    accurate even if the catalog later changes.
    """

    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id", ondelete="CASCADE"))
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"))
    quantity = Column(Integer, nullable=False, default=1)
    size = Column(String(10), nullable=False)

    # Snapshot of product attributes captured at the moment of purchase.
    main_category = Column(String(100), nullable=True)
    sub_category = Column(String(100), nullable=True)
    brand_name = Column(String(100), nullable=True)
    price = Column(Float, nullable=False)

    # Line total (price * quantity) frozen at purchase time.
    subtotal = Column(Float, nullable=False)

    order = relationship("Order", back_populates="items")
    product = relationship("Product")


from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Boolean, Float
from sqlalchemy.orm import relationship
from datetime import datetime


class Brand(Base):
    """A fashion brand in the catalog, identified by a unique name."""

    __tablename__ = "brands"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True)
    description = Column(String(255), nullable=True)
    image_url = Column(String(255), nullable=True)


class FavoriteBrand(Base):
    """Join record marking a ``Brand`` as a favorite for a ``User``.

    Associates one user with one brand; cascades on deletion of either side.
    """

    __tablename__ = "favorite_brands"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    brand_id = Column(Integer, ForeignKey("brands.id", ondelete="CASCADE"))

    brand = relationship("Brand")


class UserAddress(Base):
    """A saved delivery address belonging to a ``User``.

    A user may have many addresses; ``is_default`` flags the preferred one.
    """

    __tablename__ = "user_addresses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    full_name = Column(String(100), nullable=False)
    phone_number = Column(String(20), nullable=False)
    province = Column(String(100), nullable=False)
    city = Column(String(100), nullable=False)
    area_code = Column(String(20), nullable=True)
    complete_address = Column(String(255), nullable=False)
    label = Column(String(20), default="Home")
    is_default = Column(Boolean, default=False)


class ProductReview(Base):
    """A user's rating and comment for a ``Product``.

    Many reviews belong to one ``User`` and one ``Product``.
    """

    __tablename__ = "product_reviews"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"))
    rating = Column(Integer, nullable=False)
    comment = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User")
    product = relationship("Product")


class Notification(Base):
    """An in-app notification delivered to a ``User``.

    Many notifications belong to one user; ``is_read`` tracks read state.
    """

    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))
    title = Column(String(100), nullable=False)
    message = Column(String(255), nullable=False)
    # Defaults to unread when the notification is created.
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class TryOnHistory(Base):
    """A record of a virtual try-on a user performed on a product.

    Links one ``User`` to one ``Product`` and stores the generated image.
    """

    __tablename__ = "tryon_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    product_id = Column(Integer, ForeignKey("products.id"))
    tryon_image_url = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
