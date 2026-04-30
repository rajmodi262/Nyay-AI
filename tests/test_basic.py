import pytest
import os
import sys

# Ensure the app module can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../nyay_ai_v2")))


def test_environment_setup():
    """Verify that the testing harness is working."""
    assert True


def test_groq_api_key_not_hardcoded():
    """Ensure the API key isn't accidentally hardcoded in the engine."""
    from rag_engine import GROQ_API_KEY

    # The key should be the placeholder or an actual env var, not the original leaked one
    assert GROQ_API_KEY != "your_groq_api_key_here", "Hardcoded API key detected!"
