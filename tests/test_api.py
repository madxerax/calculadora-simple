import math

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def calc(expression, angle_mode="rad", ans=0):
    return client.post(
        "/api/evaluate",
        json={"expression": expression, "angle_mode": angle_mode, "ans": ans},
    )


@pytest.mark.parametrize(
    "expression, mode, expected",
    [
        ("2+3*4", "rad", 14),
        ("2^10", "rad", 1024),
        ("sqrt(16) + 5!", "rad", 124),
        ("sin(30)", "deg", 0.5),
        ("cos(pi)", "rad", -1),
        ("asin(1)", "deg", 90),
        ("log(1000)", "rad", 3),
        ("log(8, 2)", "rad", 3),
        ("ln(e)", "rad", 1),
        ("root(27, 3)", "rad", 3),
        ("(2+3)!", "rad", 120),
        ("10 % 3", "rad", 1),
        ("2×3÷4", "rad", 1.5),
        ("-2^2", "rad", -4),
    ],
)
def test_evaluate(expression, mode, expected):
    res = calc(expression, mode)
    assert res.status_code == 200, res.text
    assert math.isclose(res.json()["result"], expected, abs_tol=1e-9)


def test_ans():
    assert calc("ans * 2", ans=21).json()["result"] == 42


@pytest.mark.parametrize(
    "expression",
    ["1/0", "sqrt(-1)", "2+", "__import__('os')", "foo(1)", "x", "(-1)!", "9^99999", ""],
)
def test_errors(expression):
    res = calc(expression)
    assert res.status_code in (400, 422)


def test_functions_and_health():
    assert client.get("/api/health").json() == {"status": "ok"}
    assert "sin(x)" in client.get("/api/functions").json()["functions"]


def test_index_served():
    res = client.get("/")
    assert res.status_code == 200
    assert "Calculadora" in res.text
