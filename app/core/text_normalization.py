def to_title_label(value: str) -> str:
    collapsed = " ".join(value.strip().split())
    return collapsed.title()


def clean_optional(value: str | None) -> str | None:
    """Trims an optional text, such as a Spanish translation; blank becomes None."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def keep_or_replace(sent: bool, value: str | None, current: str | None) -> str | None:
    """An optional field on edit: the new value when the client sent it, else the stored one.

    Clients that do not know the field yet (the web before my-vocabulary#1)
    must not erase it, so leaving it out keeps it; sending null clears it.
    """
    return clean_optional(value) if sent else current
