"""
DeviceParameter reading helpers shared by device, track, and mixing tools.

In Live 12, DeviceParameter.display_value is a float, not the text Live shows;
str_for_value(value) returns that text. value_items raises a RuntimeError on
parameters that are not quantized, so it is read only when is_quantized is true.
"""


def param_display_text(param):
    """Return the parameter's current value formatted as Live displays it.

    Args:
        param: A Live DeviceParameter.

    Returns:
        str: The formatted text (e.g. "10.6 s"), or the raw value as text when
        the parameter cannot format it. Surrounding whitespace is stripped:
        unitless parameters come back from Live with a trailing space ("0.50 ").
    """
    try:
        return str(param.str_for_value(param.value)).strip()
    except Exception:
        return str(param.value)


def param_is_quantized(param):
    """Return True when the parameter has discrete steps.

    Args:
        param: A Live DeviceParameter.

    Returns:
        bool: The parameter's is_quantized flag, or False when absent.
    """
    return bool(getattr(param, "is_quantized", False))


def param_value_items(param):
    """Return the parameter's value item labels, or [] when it is not quantized.

    Args:
        param: A Live DeviceParameter.

    Returns:
        list[str]: Labels for each discrete step; empty for continuous parameters.
    """
    if not param_is_quantized(param):
        return []
    return [str(v) for v in param.value_items]


def param_info(param, index=None):
    """Return the enriched description of a parameter used by parameter-listing tools.

    Args:
        param: A Live DeviceParameter.
        index: Optional position in the device's parameter list; included when given.

    Returns:
        dict: index (when given), name, raw_value, display_value, min, max,
        is_quantized, value_items.
    """
    info = {} if index is None else {"index": index}
    info.update(
        {
            "name": str(param.name),
            "raw_value": float(param.value),
            "display_value": param_display_text(param),
            "min": float(param.min),
            "max": float(param.max),
            "is_quantized": param_is_quantized(param),
            "value_items": param_value_items(param),
        }
    )
    return info
