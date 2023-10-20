from app.classifier import classify


def test_detects_urgent_and_high_value():
    s = classify("I need to sign a contract urgently before my court date")
    assert s["urgent"] is True
    assert s["high_value"] is True


def test_detects_matter():
    s = classify("I have a question about my visa application")
    assert s["matter"] == "immigration"
