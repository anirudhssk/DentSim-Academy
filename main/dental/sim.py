"""Streamlit wrapper for the Three.js dental simulation component."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import streamlit.components.v1 as components

_COMPONENT_DIR = Path(__file__).resolve().parent.parent / "components" / "dental_sim"
_dental_sim = components.declare_component("dental_sim", path=str(_COMPONENT_DIR))


def dental_simulator(
    *, procedure_id: str, run_id: str, student_name: str, key: str
) -> dict[str, Any] | None:
    """Render the lab and return the last message sent by the frontend.

    Messages are one of ``{"type": "complete", ...}``, ``{"type": "exit", ...}``
    or ``{"type": "error", ...}``.  The caller is responsible for de-duplicating
    a message with ``run_id``.
    """
    return _dental_sim(
        procedure=procedure_id,
        run_id=run_id,
        student=student_name,
        key=key,
        default=None,
    )
