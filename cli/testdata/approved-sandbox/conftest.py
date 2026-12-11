"""Fixture used only to verify the regression sandbox's execution contract."""
import os

import pytest


@pytest.fixture
def runner_identity():
    return {"uid": os.getuid()}
