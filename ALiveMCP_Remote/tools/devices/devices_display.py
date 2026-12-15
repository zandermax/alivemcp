"""
Device parameter display value tools.

Single responsibility: reading parameter values as formatted UI strings and
collecting full enriched parameter info from track devices.
"""

from ..core.params import param_display_text, param_info


class DevicesDisplayMixin:
    # ========================================================================
    # DEVICE PARAMETER DISPLAY VALUES
    # ========================================================================

    def get_device_param_display_value(self, track_index, device_index, param_index):
        """Get a device parameter's value as Live displays it (e.g. "10.6 s").

        See Also:
            Wiki: docs/wiki/tools/get_device_param_display_value.md

        Args:
            track_index: 0-based track index.
            device_index: 0-based device index on the track.
            param_index: 0-based parameter index on the device.

        Returns:
            {"ok", "display_value", "raw_value", "name"}; display_value is the
            formatted text and raw_value the underlying number.

        Raises:
            Nothing; errors are returned as {"ok": False, "error": ...}."""
        try:
            track = self.song.tracks[track_index]
            device = track.devices[device_index]
            param = device.parameters[param_index]
            return {
                "ok": True,
                "display_value": param_display_text(param),
                "raw_value": float(param.value),
                "name": str(param.name),
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def get_all_param_display_values(self, track_index, device_index):
        """Get all enriched parameter info for a device on a regular track

        See Also:
            Wiki: docs/wiki/tools/get_all_param_display_values.md

        Args:
            track_index: 0-based track index.
            device_index: 0-based device index on the track.

        Returns:
            {"ok", "device_name", "count", "parameters"}; each parameter has index,
            name, raw_value, display_value, min, max, is_quantized, value_items.

        Raises:
            Nothing; errors are returned as {"ok": False, "error": ...}."""
        try:
            track = self.song.tracks[track_index]
            device = track.devices[device_index]
            params_info = [param_info(p, i) for i, p in enumerate(device.parameters)]
            return {
                "ok": True,
                "device_name": str(device.name),
                "count": len(params_info),
                "parameters": params_info,
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}
