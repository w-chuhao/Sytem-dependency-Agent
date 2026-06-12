from typing import Any


# Converts recalled profile facts into the stable response shape consumed by graph chat.
def build_user_preference_memory_references(profile_preferences: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "type": "user_preference",
            "key": item.get("key"),
            "value": item.get("value"),
            "confidence": item.get("confidence"),
        }
        for item in profile_preferences
        if isinstance(item, dict) and item.get("key")
    ]
