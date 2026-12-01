import pytest
from fastapi import HTTPException

from app.routers.exercises import PHASES, search


def test_unknown_phase_is_rejected():
    with pytest.raises(HTTPException) as err:
        search(phase="stretching", _=None, db=None)
    assert err.value.status_code == 400


def test_phases_cover_warmup_main_cooldown():
    assert PHASES == {"warmup", "main", "cooldown"}
