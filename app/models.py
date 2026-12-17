"""Pydantic request and response models shared by the API routes."""

from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, Field

EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Standard paginated envelope."""

    items: list[T]
    page: int
    size: int
    total: int


class LoginIn(BaseModel):
    email: str
    password: str


class TokenOut(BaseModel):
    token: str


class CustomerIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(pattern=EMAIL_PATTERN)


class Customer(CustomerIn):
    id: int
    created_at: str


class ProductIn(BaseModel):
    sku: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=120)
    price_cents: int = Field(gt=0)
    stock: int = Field(ge=0)
    category: str = Field(default="general", max_length=40)


class Product(ProductIn):
    id: int


class OrderItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, le=100)


class OrderIn(BaseModel):
    customer_id: int
    items: list[OrderItemIn] = Field(min_length=1)


class OrderItem(BaseModel):
    product_id: int
    quantity: int
    unit_price_cents: int


class Order(BaseModel):
    id: int
    customer_id: int
    status: str
    subtotal_cents: int
    discount_cents: int
    tax_cents: int
    # Exposed to clients as plain "total" (still an integer number of cents).
    total: int = Field(validation_alias="total_cents")
    created_at: str
    items: list[OrderItem]


class PaymentIn(BaseModel):
    amount_cents: int = Field(gt=0)
    kind: Literal["charge", "refund"] = "charge"


class PaymentsSummary(BaseModel):
    charged_cents: int
    refunded_cents: int
    net_cents: int
    payment_count: int


class TopCustomer(BaseModel):
    customer_id: int
    name: str
    order_count: int
    spent_cents: int
