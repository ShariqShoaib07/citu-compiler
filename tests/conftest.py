import sys, pathlib
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from citu.messages import set_lang


@pytest.fixture(autouse=True)
def english_messages():
    """The default language is Roman Urdu; the older tests check English text."""
    set_lang("en")
    yield
    set_lang("ur")
