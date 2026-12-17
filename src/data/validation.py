"""CSV contracts shared by the warehouse and forecasting pipeline."""

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

SCHEMAS = {
    "customers": "customer_id customer_unique_id customer_zip_code_prefix customer_city customer_state",
    "products": (
        "product_id product_category_name product_name_lenght product_description_lenght "
        "product_photos_qty product_weight_g product_length_cm product_height_cm product_width_cm"
    ),
    "sellers": "seller_id seller_zip_code_prefix seller_city seller_state",
    "orders": (
        "order_id customer_id order_status order_purchase_timestamp order_approved_at "
        "order_delivered_carrier_date order_delivered_customer_date order_estimated_delivery_date"
    ),
    "order_items": "order_id order_item_id product_id seller_id shipping_limit_date price freight_value",
}
STATES = {
    "AC",
    "AL",
    "AP",
    "AM",
    "BA",
    "CE",
    "DF",
    "ES",
    "GO",
    "MA",
    "MT",
    "MS",
    "MG",
    "PA",
    "PB",
    "PR",
    "PE",
    "PI",
    "RJ",
    "RN",
    "RS",
    "RO",
    "RR",
    "SC",
    "SP",
    "SE",
    "TO",
}
STATUSES = {
    "delivered",
    "shipped",
    "canceled",
    "unavailable",
    "invoiced",
    "processing",
    "created",
    "approved",
}
IDENTIFIER = re.compile(r"[0-9a-f]{32}")
STAMP = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d", re.ASCII)


def cents(value):
    try:
        amount = Decimal(value)
    except InvalidOperation as error:
        raise ValueError("invalid money") from error
    if (
        not amount.is_finite()
        or amount < 0
        or amount > 10**12
        or not re.fullmatch(r"[0-9]+(?:\.[0-9]{1,2}0*)?", value)
    ):
        raise ValueError("expected nonnegative BRL with centavo precision")
    return int(amount * 100)


def positive_id(value):
    if not value.isascii() or not value.isdecimal() or not 0 < int(value) <= 2**63 - 1:
        raise ValueError("invalid item number")
    return int(value)


def timestamp(value):
    if not STAMP.fullmatch(value):
        raise ValueError("expected YYYY-MM-DD HH:MM:SS")
    return datetime.fromisoformat(value)


def validate_row(name, row):
    ids = {
        "orders": (0, 1),
        "customers": (0, 1),
        "products": (0,),
        "sellers": (0,),
        "order_items": (0, 2, 3),
    }
    for index in ids[name]:
        if not IDENTIFIER.fullmatch(row[index]):
            raise ValueError(f"invalid {SCHEMAS[name].split()[index]}")
    if name in ("customers", "sellers"):
        if not row[-2].strip() or row[-1] not in STATES or not re.fullmatch("[0-9]{5}", row[-3]):
            raise ValueError("invalid city, state or ZIP prefix")
    elif name == "products":
        if any(v and (not v.isascii() or not v.isdecimal()) for v in row[2:]):
            raise ValueError("expected nonnegative product attributes")
    elif name == "orders":
        if row[2] not in STATUSES:
            raise ValueError("unknown order_status")
        purchase = timestamp(row[3])
        for index, value in enumerate(row[4:], 4):
            if value and timestamp(value).date() < purchase.date() and index in (6, 7):
                raise ValueError("delivery or due date precedes purchase")
    else:
        positive_id(row[1])
        timestamp(row[4])
        cents(row[5])
        cents(row[6])
