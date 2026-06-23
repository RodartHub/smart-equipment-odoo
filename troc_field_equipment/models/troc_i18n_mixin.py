# -*- coding: utf-8 -*-


def troc_selection_label(record, field_name, value):
    """Return translated selection label for the current user language."""
    if not value:
        return None
    field_info = record.fields_get([field_name])[field_name]
    selection = dict(field_info.get('selection') or [])
    return selection.get(value, value)
