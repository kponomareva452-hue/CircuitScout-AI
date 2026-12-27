"""Convert illustrative GBP catalogue prices once, rounding each unit to cents."""
from decimal import Decimal, ROUND_HALF_UP

SYMBOLS = {"GBP": "£", "EUR": "€", "USD": "$", "UAH": "₴"}
# Demo values only; users can replace these in Project Builder.
EXAMPLES = {"GBP": 1.0, "EUR": 1.15, "USD": 1.30, "UAH": 55.0}


def unit_cents(price, rate):
    return int((Decimal(str(price))*Decimal(str(rate))*100).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP))


def inventory_breakdown(parts, rate):
    """Price all required parts, including the ones fully covered by stock."""
    rows = parts.copy()
    cents = rows["price_gbp"].map(lambda p: unit_cents(p, rate))
    rows["required"] = rows["quantity"]
    rows["quantity"] = (rows["required"] - rows["owned"]).clip(lower=0)
    rows["used"] = rows["required"] - rows["quantity"]
    amounts = cents * rows["quantity"]
    savings = cents * rows["used"]
    rows["unit_price"] = cents / 100
    rows["subtotal"] = amounts / 100
    rows["saved"] = savings / 100
    return rows, int(amounts.sum()) / 100, int(savings.sum()) / 100


def shopping_list(parts, rate):
    rows, total, saved = inventory_breakdown(parts, rate)
    return rows[rows["quantity"] > 0], total, saved


def shopping_csv(items, currency):
    export = items[["name", "quantity", "unit_price", "subtotal"]].copy()
    export.columns = ["Component", "To buy", f"Unit price {currency}", f"Estimate {currency}"]
    return export.to_csv(index=False, float_format="%.2f").encode("utf-8-sig")
