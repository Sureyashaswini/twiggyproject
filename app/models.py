from datetime import datetime, timezone
from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, Text, JSON, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from .db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), default="Guest")
    email: Mapped[str | None] = mapped_column(String(180), unique=True, nullable=True, index=True)
    password_hash: Mapped[str | None] = mapped_column(String(256), nullable=True, default=None)
    token: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    diet: Mapped[str] = mapped_column(String(30), default="nonveg")  # veg | jain | eggetarian | nonveg
    dietary: Mapped[list] = mapped_column(JSON, default=list)
    allergens: Mapped[list] = mapped_column(JSON, default=list)
    city: Mapped[str] = mapped_column(String(80), default="Bengaluru")
    address: Mapped[str] = mapped_column(String(300), default="")
    lat: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    budget: Mapped[float] = mapped_column(Float, default=500.0)
    applied_coupon: Mapped[str | None] = mapped_column(String(60), nullable=True, default=None)
    last_dish_id: Mapped[str | None] = mapped_column(String(40), nullable=True, default=None)
    last_restaurant_id: Mapped[str | None] = mapped_column(String(40), nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Restaurant(Base):
    __tablename__ = "restaurants"
    # Preserve exact official dataset IDs: "R001" .. "R120"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    cuisine: Mapped[str] = mapped_column(String(100), default="", index=True)
    city: Mapped[str] = mapped_column(String(100), default="", index=True)
    area: Mapped[str] = mapped_column(String(120), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    lat: Mapped[float] = mapped_column(Float, default=12.9716)
    lng: Mapped[float] = mapped_column(Float, default=77.5946)
    rating: Mapped[float] = mapped_column(Float, default=4.3)
    open_hours: Mapped[str] = mapped_column(String(60), default="10:00-23:00")
    is_open: Mapped[bool] = mapped_column(Boolean, default=True)
    price_band: Mapped[int] = mapped_column(Integer, default=2)
    eta: Mapped[int] = mapped_column(Integer, default=28)
    price_for_two: Mapped[float] = mapped_column(Float, default=400.0)
    is_veg_only: Mapped[bool] = mapped_column(Boolean, default=False)
    image_key: Mapped[str] = mapped_column(String(80), default="north_indian")
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)


class Dish(Base):
    __tablename__ = "dishes"
    # Preserve exact official dataset IDs: "D0001" .. "D3000"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"), index=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    veg_type: Mapped[str] = mapped_column(String(20), default="veg")  # veg | egg | nonveg
    jain_friendly: Mapped[bool] = mapped_column(Boolean, default=False)
    spice_level: Mapped[int] = mapped_column(Integer, default=2)  # 0..5
    price: Mapped[float] = mapped_column(Float)
    prep_minutes: Mapped[int] = mapped_column(Integer, default=15)
    rating: Mapped[float] = mapped_column(Float, default=4.2)
    category: Mapped[str] = mapped_column(String(100), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    dietary: Mapped[list] = mapped_column(JSON, default=list)
    allergens: Mapped[list | None] = mapped_column(JSON, nullable=True, default=None)
    allergen_data_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    available: Mapped[bool] = mapped_column(Boolean, default=True)
    calories: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None)
    image_key: Mapped[str] = mapped_column(String(80), default="north_indian")
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)


class Offer(Base):
    __tablename__ = "offers"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(160), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    discount_type: Mapped[str] = mapped_column(String(30), default="percentage")
    discount_value: Mapped[float] = mapped_column(Float, default=0.0)
    max_discount: Mapped[float | None] = mapped_column(Float, nullable=True, default=None)
    min_order: Mapped[float] = mapped_column(Float, default=0.0)
    restaurant_ids: Mapped[list | None] = mapped_column(JSON, nullable=True, default=None)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=True)
    expires_at: Mapped[str | None] = mapped_column(String(64), nullable=True, default=None)


class CartItem(Base):
    __tablename__ = "cart_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"), index=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class OrderPreview(Base):
    __tablename__ = "order_previews"
    id: Mapped[int] = mapped_column(primary_key=True)
    confirmation_id: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    cart_signature: Mapped[str] = mapped_column(String(128))
    subtotal: Mapped[float] = mapped_column(Float)
    discount: Mapped[float] = mapped_column(Float, default=0.0)
    final_total: Mapped[float] = mapped_column(Float)
    offer_code: Mapped[str | None] = mapped_column(String(60), nullable=True, default=None)
    high_value_required: Mapped[bool] = mapped_column(Boolean, default=False)
    high_value_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    used: Mapped[bool] = mapped_column(Boolean, default=False)
    invalidated: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="PLACED")  # PLACED|ACCEPTED|PREPARING|OUT_FOR_DELIVERY|DELIVERED|CANCELLED
    restaurant_names: Mapped[list] = mapped_column(JSON, default=list)
    eta_min: Mapped[int] = mapped_column(Integer, default=30)
    delivery_address: Mapped[str] = mapped_column(String(300), default="")
    subtotal: Mapped[float] = mapped_column(Float, default=0.0)
    discount: Mapped[float] = mapped_column(Float, default=0.0)
    total: Mapped[float] = mapped_column(Float)
    offer_code: Mapped[str | None] = mapped_column(String(60), nullable=True, default=None)
    offer_description: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    items: Mapped[list] = mapped_column(JSON, default=list)
    tracking_history: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class GroupCart(Base):
    """Bonus: shared group order cart allowing friends to add items via share code."""
    __tablename__ = "group_carts"
    id: Mapped[int] = mapped_column(primary_key=True)
    share_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    host_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(160), default="Group Order")
    items: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class SavedAddress(Base):
    """Swiggy-style saved delivery addresses per user (Home / Work / Other)."""
    __tablename__ = "saved_addresses"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    label: Mapped[str] = mapped_column(String(40), default="Home")  # Home | Work | Other
    flat_no: Mapped[str] = mapped_column(String(120), default="")
    area: Mapped[str] = mapped_column(String(200), default="")
    landmark: Mapped[str] = mapped_column(String(160), default="")
    city: Mapped[str] = mapped_column(String(80), default="Bengaluru")
    pincode: Mapped[str] = mapped_column(String(16), default="")
    distance_km: Mapped[float] = mapped_column(Float, default=3.5)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class EvalIntent(Base):
    __tablename__ = "eval_intents"
    id: Mapped[int] = mapped_column(primary_key=True)
    intent_key: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(60), default="general")
    profile: Mapped[dict] = mapped_column(JSON, default=dict)
    prompt: Mapped[str] = mapped_column(Text, default="")
    expect: Mapped[dict] = mapped_column(JSON, default=dict)
    expected_tools: Mapped[list] = mapped_column(JSON, default=list)
    expected_outcome: Mapped[str] = mapped_column(Text, default="")
