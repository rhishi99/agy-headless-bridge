"""Model IDs are forwarded as given: no built-in names, aliases or defaults."""

import pytest

from agy_headless_bridge import _delegation, bridge


@pytest.mark.parametrize("model", ["flash", "pro", "some-future-model-high"])
def test_any_model_name_is_forwarded_without_a_catalog_lookup(monkeypatch, model):
    monkeypatch.setattr(bridge, "list_models", lambda *a, **k: pytest.fail("catalog lookup"))
    monkeypatch.setattr(bridge, "_run_direct", lambda argv, *args: (
        argv[argv.index("--model") + 1], 0))
    monkeypatch.setenv(bridge.MODE_ENV, "direct")
    assert bridge.run_result("hello", agy_path="fixture-agy", model=model).text == model


def test_delegation_has_no_built_in_model():
    assert _delegation.DelegationSession._model({}) is None
    assert "gemini" not in str(_delegation._MODEL).lower()
