import pytest

from backend.error_tables import integration_error_table, root_error_table, tolerance_table


def test_error_table_convergence_orders():
    rows = integration_error_table()
    assert rows[-2]["trap_order"] == pytest.approx(2, abs=0.1)
    assert rows[-2]["simp_order"] == pytest.approx(4, abs=0.2)


def test_root_table_matches_exact():
    rows = root_error_table(tol=1e-8)
    assert len(rows) == 4
    for r in rows:
        assert r["bisection_abs_error"] < 1e-7
        assert r["newton_abs_error"] < 1e-7
        assert r["newton_iters"] < r["bisection_iters"]


def test_tolerance_table_monotone():
    rows = tolerance_table()
    iters = [r["bisection_iters"] for r in rows]
    assert iters == sorted(iters)
