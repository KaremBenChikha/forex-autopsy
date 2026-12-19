import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.abspath(os.path.join(HERE, ".."))
COMMON = os.path.abspath(os.path.join(HERE, "..", "..", "lab", "common"))
for p in (COMMON, PARENT):
    if p not in sys.path:
        sys.path.insert(0, p)


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Any OANDA load (and so token loading in oanda_data._env) fails loudly instead of touching secrets."""
    import oanda_data

    def boom(*a, **k):
        raise AssertionError("test tried to reach OANDA / load the token")
    for name in ("load", "fetch_range", "get", "_env"):
        monkeypatch.setattr(oanda_data, name, boom)
