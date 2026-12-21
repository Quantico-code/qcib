from reportforge.config import load_config
from reportforge.report import build


def test_public_api_unchanged():
    assert callable(load_config)
    assert callable(build)
