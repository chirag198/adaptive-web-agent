"""Model selector tests."""
from src.services.model_selector import estimate_complexity, select_model


def test_select_model_routing():
    assert "haiku" in select_model("simple").lower()
    assert "sonnet" in select_model("medium").lower()
    assert "opus" in select_model("complex").lower()


def test_estimate_complexity_creative_is_complex():
    assert estimate_complexity("Write me a poem", expected_output_kind="creative") == "complex"


def test_estimate_complexity_short_json_is_simple():
    assert estimate_complexity("classify: spam?", expected_output_kind="label") == "simple"


def test_estimate_complexity_default_medium():
    assert estimate_complexity("Some normal request") == "medium"
