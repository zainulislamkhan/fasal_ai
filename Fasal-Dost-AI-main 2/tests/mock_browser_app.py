"""Test-only Streamlit entry point. NEVER deploy this file as the farmer app."""
import sys
import time
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import main as app  # noqa: E402


def slow_healthy_vision(_image, crop):
    st.session_state["qa_mock_requests"] = st.session_state.get("qa_mock_requests", 0) + 1
    time.sleep(3.0)
    return {"disease_key": "wheat_healthy", "disease_name": "Healthy Wheat Leaf",
            "confidence": 90, "is_healthy": True, "image_quality": "usable",
            "crop_match": "matches", "needs_clearer_photo": False, "api_failed": False,
            "vision_provider": "TEST FIXTURE — no live API", "calls": {}}


app.analyze_image = slow_healthy_vision
app.main()
st.caption(f"QA mocked requests: {st.session_state.get('qa_mock_requests', 0)}")
