"""Convert illustrative GBP catalogue prices once, rounding each unit to cents."""
from decimal import Decimal, ROUND_HALF_UP

SYMBOLS = {"GBP": "£", "EUR": "€", "USD": "$", "UAH": "₴"}
# Demo values only; users can replace these in Project Builder.
EXAMPLES = {"GBP": 1.0, "EUR": 1.15, "USD": 1.30, "UAH": 55.0}


def unit_cents(price, rate):
    return int((Decimal(str(price))*Decimal(str(rate))*100).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP))


def shopping_list(parts, rate):
    rows = parts.copy()
    cents = rows["price_gbp"].map(lambda p: unit_cents(p, rate))
    full = int((cents * rows["quantity"]).sum())
    rows["unit_price"] = cents / 100
    rows["quantity"] = (rows["quantity"]-rows["owned"]).clip(lower=0)
    amounts = cents * rows["quantity"]
    rows["subtotal"] = amounts / 100
    total = int(amounts.sum())
    return rows[rows["quantity"] > 0], total / 100, (full-total) / 100


def shopping_csv(items, currency):
    export = items[["name", "quantity", "unit_price", "subtotal"]].copy()
    export.columns = ["Component", "To buy", f"Unit price {currency}", f"Estimate {currency}"]
    return export.to_csv(index=False, float_format="%.2f").encode("utf-8-sig")
