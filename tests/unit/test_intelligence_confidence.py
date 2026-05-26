"""Intelligence service confidence tests (pure-logic)."""
from src.services.intelligence import IntelligenceService


def test_confidence_baseline():
    assert IntelligenceService.calculate_confidence(
        successful_uses=10, corrections=0
    ) == 100


def test_confidence_penalizes_corrections():
    score = IntelligenceService.calculate_confidence(successful_uses=5, corrections=1)
    # 5*10 - 1*20 = 30
    assert score == 30


def test_confidence_context_match_bonus():
    score = IntelligenceService.calculate_confidence(
        successful_uses=3, corrections=0, context_match=True
    )
    # 3*10 + 15 = 45
    assert score == 45


def test_confidence_clamped():
    assert IntelligenceService.calculate_confidence(successful_uses=0, corrections=100) == 0
    assert IntelligenceService.calculate_confidence(successful_uses=100, corrections=0) == 100
