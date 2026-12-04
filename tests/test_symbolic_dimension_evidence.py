"""Authored terms keep their dimensional constraints: an exponent has dimension
one, a literal zero takes the dimensions of what it is added to or compared
with, and exact exponent arithmetic is read exactly. Ported from the 0.2
maintenance line (`Check exponent evidence and retain polymorphic zero
dimensions`) onto the core's judgements."""

import pytest
import sympy as sp

from bridgman import DimensionError, dims_of_expr, explain_expr, verify_expr

F, m, t, r, n, missing = sp.symbols("F m t r n missing")
DIMS = {"F": {"M": 1, "L": 1, "T": -2}, "m": {"M": 1}, "t": {"T": 1}, "r": {}, "n": {}}


@pytest.mark.parametrize("base", [sp.Integer(2), r, sp.Integer(0)])
def test_a_dimensioned_exponent_is_refused_whatever_the_base(base):
    expr = sp.Pow(base, m, evaluate=False)
    with pytest.raises(DimensionError.DimensionedExponent):
        dims_of_expr(expr, DIMS)


def test_an_unknown_exponent_is_not_assumed_dimensionless():
    with pytest.raises(KeyError, match="missing"):
        dims_of_expr(sp.Pow(sp.Integer(2), missing, evaluate=False), DIMS)


def test_a_dimensionless_symbolic_exponent_is_still_read():
    assert dims_of_expr(sp.Pow(r, n, evaluate=False), DIMS) == {}
    assert dims_of_expr(sp.Pow(0, n, evaluate=False), DIMS) == {}


@pytest.mark.parametrize("zero", [sp.Integer(0), sp.Float(0)])
@pytest.mark.parametrize("reverse", [False, True])
def test_a_literal_zero_takes_the_dimensions_of_a_force(zero, reverse):
    lhs, rhs = (zero, F) if reverse else (F, zero)
    relation = sp.Eq(lhs, rhs, evaluate=False)
    assert verify_expr(relation, DIMS)
    result = explain_expr(relation, DIMS)
    assert result.ok
    assert result.lhs_dimensions == result.rhs_dimensions == DIMS["F"]


@pytest.mark.parametrize("zero_term", [
    sp.Integer(0),
    sp.Mul(0, m, evaluate=False),
    sp.Pow(0, 2, evaluate=False),
    sp.Abs(0, evaluate=False),
])
def test_zero_stays_free_in_sums_and_relations(zero_term):
    expr = sp.Add(F, zero_term, evaluate=False)
    assert dims_of_expr(expr, DIMS) == DIMS["F"]
    assert verify_expr(sp.Eq(F, zero_term, evaluate=False), DIMS)


@pytest.mark.parametrize("expr,error", [
    (sp.Mul(0, missing, evaluate=False), KeyError),
    (sp.Mul(0, sp.Add(m, t, evaluate=False), evaluate=False), DimensionError.Unequal),
    (sp.Add(0, m, t, evaluate=False), DimensionError.Unequal),
    (sp.Mul(0, sp.Pow(2, m, evaluate=False), evaluate=False), DimensionError.DimensionedExponent),
])
def test_zero_does_not_hide_an_operand_it_multiplies_or_is_added_to(expr, error):
    with pytest.raises(error):
        verify_expr(sp.Eq(F, expr, evaluate=False), DIMS)


def test_a_nonzero_constant_is_still_dimension_one():
    assert not verify_expr(sp.Eq(F, 1, evaluate=False), DIMS)


def test_zero_does_not_hide_a_missing_binding_on_the_other_side():
    with pytest.raises(KeyError):
        verify_expr(sp.Eq(missing, 0, evaluate=False), DIMS)


@pytest.mark.parametrize("power", [
    sp.Mul(2, sp.Pow(2, -1, evaluate=False), evaluate=False),
    sp.Add(2, -1, evaluate=False),
])
def test_exact_exponent_arithmetic_is_read_exactly(power):
    assert dims_of_expr(sp.Pow(m, power, evaluate=False), DIMS) == DIMS["m"]


def test_a_square_root_written_as_arithmetic_is_read_exactly():
    power = sp.Mul(1, sp.Pow(2, -1, evaluate=False), evaluate=False)
    expr = sp.Pow(sp.Pow(m, 2, evaluate=False), power, evaluate=False)
    assert verify_expr(sp.Eq(m, expr, evaluate=False), DIMS)


def test_a_floating_exponent_on_a_dimensioned_base_is_still_inexact():
    with pytest.raises(DimensionError.InexactExponent):
        dims_of_expr(sp.Pow(m, sp.Float("0.5"), evaluate=False), DIMS)
