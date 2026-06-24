from monitoring.services.risk_service import get_risk_level


def detect_text(text: str):
    from rumor_model import predict_rumor

    label, confidence, all_confidences = predict_rumor(text)
    return label, confidence, all_confidences, get_risk_level(confidence)
