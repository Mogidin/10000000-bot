from __future__ import annotations

import config


def normalize_mode(mode: str) -> str:
    if mode in config.PRIORITY_PROFILES:
        return mode
    return config.DEFAULT_PRIORITY_MODE


def weights_for_mode(
    templates: list[dict],
    mode: str = config.DEFAULT_PRIORITY_MODE,
) -> dict[str, float]:
    profile = config.PRIORITY_PROFILES[normalize_mode(mode)]
    return {
        str(template["label"]): float(
            profile.get(str(template.get("category", "")), 1.0)
        )
        for template in templates
    }


def toggle_priority_mode(
    mode: str,
    key_toggles: int = 0,
    resource_toggles: int = 0,
) -> str:
    mode = normalize_mode(mode)
    if key_toggles % 2:
        if mode == config.KEY_PRIORITY_MODE:
            mode = config.DEFAULT_PRIORITY_MODE
        else:
            mode = config.KEY_PRIORITY_MODE
    if resource_toggles % 2:
        if mode == config.RESOURCE_PRIORITY_MODE:
            mode = config.DEFAULT_PRIORITY_MODE
        else:
            mode = config.RESOURCE_PRIORITY_MODE
    return mode
