"""
Lab 7 - Fuzz testing laundry_service.py with Hypothesis.

Contract the functions must follow (any input, valid or not):
  * they must NEVER raise an exception;
  * on invalid input they return None;
  * on valid input they return a sane, finite result.

Two kinds of tests per function:
  1. "no crash" fuzz tests: completely random text or None.
  2. "structured" fuzz tests: inputs shaped like real orders
     ("shirts:4", "3,5,8", "300|40") built from random pieces, so
     Hypothesis also hits number edge cases (0, negatives, nan, inf,
     huge values, blanks, extra separators).
"""
import math

from hypothesis import given, settings, strategies as st
from laundry_service import parse_order, weight_average, payable_charge

# ---------------------------------------------------------------------------
# Shared strategies
# ---------------------------------------------------------------------------

# Any text or None: the raw fuzzer input.
any_input = st.text() | st.none()

# Text that looks like a number, including the nasty cases.
number_text = st.one_of(
    st.integers().map(str),
    st.floats(allow_nan=True, allow_infinity=True).map(str),
    st.sampled_from(["", " ", "nan", "inf", "-inf", "1e309", "-0", "abc",
                     "1" * 5000, "  7  "]),
    st.text(max_size=5),
)

garment_text = st.text(max_size=15)


def _is_valid_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


# ---------------------------------------------------------------------------
# parse_order("garment:kg") -> (Garment, kg) or None
# ---------------------------------------------------------------------------

@settings(max_examples=500)
@given(any_input)
def test_parse_order_no_crash(s):
    try:
        result = parse_order(s)
    except Exception as e:
        assert False, f"parse_order crashed on {s!r} with: {type(e).__name__}: {e}"
    assert result is None or isinstance(result, tuple)


@settings(max_examples=500)
@given(garment_text, number_text, st.sampled_from([":", "::", ""]))
def test_parse_order_structured(garment, kg, sep):
    s = f"{garment}{sep}{kg}"
    try:
        result = parse_order(s)
    except Exception as e:
        assert False, f"parse_order crashed on {s!r} with: {type(e).__name__}: {e}"
    if result is not None:
        name, weight = result
        assert isinstance(name, str) and name.strip() != "", f"empty garment accepted: {s!r}"
        assert _is_valid_number(weight), f"non-finite weight {weight!r} accepted: {s!r}"
        assert weight > 0, f"non-positive weight {weight!r} accepted: {s!r}"


# ---------------------------------------------------------------------------
# weight_average("3,5,8") -> mean weight or None
# ---------------------------------------------------------------------------

@settings(max_examples=500)
@given(any_input)
def test_weight_average_no_crash(s):
    try:
        result = weight_average(s)
    except Exception as e:
        assert False, f"weight_average crashed on {s!r} with: {type(e).__name__}: {e}"
    assert result is None or _is_valid_number(result)


@settings(max_examples=500)
@given(st.lists(number_text, max_size=6))
def test_weight_average_structured(parts):
    s = ",".join(parts)
    try:
        result = weight_average(s)
    except Exception as e:
        assert False, f"weight_average crashed on {s!r} with: {type(e).__name__}: {e}"
    if result is not None:
        assert _is_valid_number(result), f"non-finite average {result!r} for {s!r}"
        assert result >= 0, f"negative average {result!r} for {s!r}"


@given(st.lists(st.integers(min_value=1, max_value=100), min_size=1, max_size=20))
def test_weight_average_is_true_mean(weights):
    """The average must be the real mean, not a floor-divided integer."""
    s = ",".join(map(str, weights))
    result = weight_average(s)
    assert result is not None
    assert math.isclose(result, sum(weights) / len(weights), rel_tol=1e-9), \
        f"weight_average({s!r}) = {result!r}, expected {sum(weights) / len(weights)!r}"


# ---------------------------------------------------------------------------
# payable_charge("charge|discount") -> amount payable or None
# ---------------------------------------------------------------------------

@settings(max_examples=500)
@given(any_input)
def test_payable_charge_no_crash(s):
    try:
        result = payable_charge(s)
    except Exception as e:
        assert False, f"payable_charge crashed on {s!r} with: {type(e).__name__}: {e}"
    assert result is None or _is_valid_number(result)


@settings(max_examples=500)
@given(number_text, number_text, st.sampled_from(["|", "||", ""]))
def test_payable_charge_structured(charge, discount, sep):
    s = f"{charge}{sep}{discount}"
    try:
        result = payable_charge(s)
    except Exception as e:
        assert False, f"payable_charge crashed on {s!r} with: {type(e).__name__}: {e}"
    if result is not None:
        assert _is_valid_number(result), f"non-finite charge {result!r} for {s!r}"
        assert result >= 0, f"negative charge {result!r} for {s!r}"


@given(st.floats(min_value=0, max_value=1e6), st.floats(min_value=0, max_value=1e6))
def test_payable_charge_never_more_than_taxed_charge(charge, discount):
    """A discount can only lower the bill, never raise it above charge + 18% GST."""
    result = payable_charge(f"{charge}|{discount}")
    assert result is not None
    assert 0 <= result <= round(charge * 1.18, 2) + 0.01
