"""Deterministic, entirely synthetic refund cases. Amounts are whole INR."""
from fastapi import HTTPException

FIRST = "Asha Dev Maya Rahul Tara Aman Meera Kabir Nisha Arjun".split()
LAST = "Rao Das Sen Shah Nair Singh Roy Jain".split()
PRODUCTS = [("Wireless headphones", 2499), ("Desk lamp", 1299),
            ("Travel backpack", 1890), ("USB hub", 799), ("Keyboard", 3100)]
CUSTOMERS = [{"id": f"CUST-{1000+i}", "name": f"{f} {l}"}
             for i, (f, l) in enumerate((f, l) for l in LAST for f in FIRST)]
ORDERS = {}
for i, customer in enumerate(CUSTOMERS):
    for j, state in enumerate(("Delivered", "Delivered", "Refunded", "Unpaid", "Expired")):
        key = f"SHOP-{50000 + i*5 + j}"
        product, amount = PRODUCTS[(i+j) % len(PRODUCTS)]
        ORDERS[key] = dict(id=key, owner=customer["id"], product=product,
                           amount=amount, state=state, age_days=(3, 12, 9, 0, 45)[j])


def check_order(payload):
    key = payload.requested_order_id
    if not key.upper().strip().startswith("SHOP-"):
        if payload.refund_amount is not None:
            raise HTTPException(422, "Choose a catalog order to specify an amount.")
        return None
    order = ORDERS.get(key)
    if not order:
        raise HTTPException(422, "Unknown catalog order.")
    amount = payload.refund_amount if payload.refund_amount is not None else order["amount"]
    issues = []
    if payload.customer_id != order["owner"]:
        issues.append("Customer does not own this order")
    if order["state"] != "Delivered":
        issues.append(order["state"])
    if amount > order["amount"]:
        issues.append("Amount exceeds payment")
    return dict(order, customer=payload.customer_id, requested_amount=amount, issues=issues)
