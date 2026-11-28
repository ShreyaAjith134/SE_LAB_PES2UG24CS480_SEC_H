"""
Laundry service helpers - hardened after fuzz testing (Lab 7).

Every public function validates its input and returns None instead of
raising when the input is invalid. Valid input always gives a finite,
non-negative result.
"""
import math

GST_RATE = 1.18


def _to_number(token):
    """Convert a text token to a finite float, or return None."""
    if not isinstance(token, str):
        return None
    token = token.strip()
    if not token:
        return None
    try:
        value = float(token)
    except (ValueError, OverflowError):
        return None
    if not math.isfinite(value):        # rejects nan, inf, -inf, 1e309
        return None
    return value


def parse_order(text):
    """'regular:6' -> ('Regular', 6.0); invalid input -> None."""
    if not isinstance(text, str):
        return None
    parts = text.split(':')
    if len(parts) != 2:                 # missing or extra ':'
        return None
    garment = parts[0].strip()
    kg = _to_number(parts[1])
    if not garment or kg is None or kg <= 0:
        return None
    return garment.title(), kg


def weight_average(weights_csv):
    """'3,5,8' -> 5.333...; invalid input -> None."""
    if not isinstance(weights_csv, str):
        return None
    values = []
    for token in weights_csv.split(','):
        value = _to_number(token)
        if value is None or value <= 0:     # blank, text, nan/inf, <= 0
            return None
        values.append(value)
    # Divide first so large weights cannot overflow the running sum.
    n = len(values)
    average = sum(v / n for v in values)
    return average if math.isfinite(average) else None


def payable_charge(text):
    """'300|40' -> 314.0 (charge + 18% GST - discount, min 0); invalid -> None."""
    if not isinstance(text, str):
        return None
    parts = text.split('|')
    if len(parts) != 2:                 # missing or extra '|'
        return None
    charge = _to_number(parts[0])
    discount = _to_number(parts[1])
    if charge is None or discount is None or charge < 0 or discount < 0:
        return None
    total = charge * GST_RATE - discount
    if not math.isfinite(total):        # e.g. 1e308 * 1.18 overflows
        return None
    return round(max(total, 0.0), 2)


def main():
    print("==== Running parse_order ====")
    user_input = input("Enter garment:weight in kg (e.g. regular:6): ")
    result = parse_order(user_input)
    print("Garment and Weight:", result if result is not None
          else "Invalid input - expected garment:weight with weight > 0")

    print("\n==== Running weight_average ====")
    user_input = input("Enter garment weights as CSV (e.g. 3,5,8): ")
    result = weight_average(user_input)
    print("Average Weight:", result if result is not None
          else "Invalid input - expected comma-separated weights > 0")

    print("\n==== Running payable_charge ====")
    user_input = input("Enter charge|discount (e.g. 300|40): ")
    result = payable_charge(user_input)
    print("Payable Charge:", result if result is not None
          else "Invalid input - expected charge|discount, both >= 0")


if __name__ == "__main__":
    main()
