"""Session-state helpers used by graph-chat memory orchestration."""

from typing import Any


def current_session_system_ids(session_state: dict[str, Any]) -> list[str]:
    """Read the currently grounded system ids from the session state."""
    for key in ("selectedSystems", "resolvedSystems", "visitedSystemIds"):
        values = session_state.get(key)
        if isinstance(values, list):
            system_ids = [str(value).strip() for value in values if str(value).strip()]
            if system_ids:
                return system_ids

    last_result_set = session_state.get("lastResultSet")
    if isinstance(last_result_set, dict):
        values = last_result_set.get("systemIds")
        if isinstance(values, list):
            return [str(value).strip() for value in values if str(value).strip()]
    return []
