"""
Device extras: on/off, parameter enumeration, presets, randomization, and plugin window control.

Single responsibility: supplementary device-level operations that do not fit
core parameter get/set or rack/chain management.
"""

import random

from ..core.params import param_display_text, param_value_items


class DevicesExtrasMixin:
    # ========================================================================
    # DEVICE EXTRAS
    # ========================================================================

    def set_device_on_off(self, track_index, device_index, enabled):
        """Turn device on or off

        See Also:
            Wiki: docs/wiki/tools/set_device_on_off.md

        Args:
            TODO: describe parameters.

        Returns:
            TODO: describe return value.

        Raises:
            TODO: exceptions raised."""
        try:
            if track_index < 0 or track_index >= len(self.song.tracks):
                return {"ok": False, "error": "Invalid track index"}

            track = self.song.tracks[track_index]
            if device_index < 0 or device_index >= len(track.devices):
                return {"ok": False, "error": "Invalid device index"}

            device = track.devices[device_index]
            if hasattr(device, "is_active"):
                device.is_active = bool(enabled)
                return {"ok": True, "is_active": device.is_active}
            else:
                return {"ok": False, "error": "Device does not support on/off"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def get_device_parameters(self, track_index, device_index):
        """Get all parameters for a device

        See Also:
            Wiki: docs/wiki/tools/get_device_parameters.md

        Args:
            TODO: describe parameters.

        Returns:
            TODO: describe return value.

        Raises:
            TODO: exceptions raised."""
        try:
            if track_index < 0 or track_index >= len(self.song.tracks):
                return {"ok": False, "error": "Invalid track index"}

            track = self.song.tracks[track_index]
            if device_index < 0 or device_index >= len(track.devices):
                return {"ok": False, "error": "Invalid device index"}

            device = track.devices[device_index]
            parameters = []

            for i, param in enumerate(device.parameters):
                parameters.append(
                    {
                        "index": i,
                        "name": str(param.name),
                        "value": float(param.value),
                        "min": float(param.min),
                        "max": float(param.max),
                        "is_quantized": param.is_quantized,
                        "is_enabled": param.is_enabled if hasattr(param, "is_enabled") else True,
                    }
                )

            return {
                "ok": True,
                "track_index": track_index,
                "device_index": device_index,
                "parameters": parameters,
                "count": len(parameters),
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def get_device_parameter_by_name(self, track_index, device_index, param_name):
        """Get device parameter by name

        See Also:
            Wiki: docs/wiki/tools/get_device_parameter_by_name.md

        Args:
            TODO: describe parameters.

        Returns:
            TODO: describe return value.

        Raises:
            TODO: exceptions raised."""
        try:
            if track_index < 0 or track_index >= len(self.song.tracks):
                return {"ok": False, "error": "Invalid track index"}

            track = self.song.tracks[track_index]
            if device_index < 0 or device_index >= len(track.devices):
                return {"ok": False, "error": "Invalid device index"}

            device = track.devices[device_index]

            for i, param in enumerate(device.parameters):
                if str(param.name) == param_name:
                    return {
                        "ok": True,
                        "index": i,
                        "name": str(param.name),
                        "value": float(param.value),
                        "min": float(param.min),
                        "max": float(param.max),
                    }

            return {"ok": False, "error": "Parameter '" + str(param_name) + "' not found"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def set_device_parameter_by_name(self, track_index, device_index, param_name, value):
        """Set device parameter by name.

        For quantized parameters, pass a string matching one of the value_items.
            For continuous parameters, pass a number clamped to min/max.
        Matches the first parameter whose name equals param_name.

        See Also:
            Wiki: docs/wiki/tools/set_device_parameter_by_name.md

        Args:
            track_index: 0-based track index.
            device_index: 0-based device index on the track.
            param_name: Exact parameter name.
            value: Number for continuous parameters, or a value_items label for quantized ones.

        Returns:
            {"ok", "name", "value", "display_value"} with the value after setting.

        Raises:
            Nothing; errors are returned as {"ok": False, "error": ...}."""
        try:
            if track_index < 0 or track_index >= len(self.song.tracks):
                return {"ok": False, "error": "Invalid track index"}

            track = self.song.tracks[track_index]
            if device_index < 0 or device_index >= len(track.devices):
                return {"ok": False, "error": "Invalid device index"}

            device = track.devices[device_index]

            for param in device.parameters:
                if str(param.name) != param_name:
                    continue

                if isinstance(value, str):
                    value_items = param_value_items(param)
                    if not value_items:
                        return {
                            "ok": False,
                            "error": "Parameter has no value_items for string lookup",
                        }
                    try:
                        idx = value_items.index(value)
                    except ValueError:
                        return {
                            "ok": False,
                            "error": "'" + value + "' not in value_items: " + str(value_items),
                        }
                    param.value = float(idx)
                else:
                    clamped = max(float(param.min), min(float(param.max), float(value)))
                    param.value = clamped

                return {
                    "ok": True,
                    "name": str(param.name),
                    "value": float(param.value),
                    "display_value": param_display_text(param),
                }

            return {"ok": False, "error": "Parameter '" + str(param_name) + "' not found"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def delete_device(self, track_index, device_index):
        """Delete device from track

        See Also:
            Wiki: docs/wiki/tools/delete_device.md

        Args:
            TODO: describe parameters.

        Returns:
            TODO: describe return value.

        Raises:
            TODO: exceptions raised."""
        try:
            if track_index < 0 or track_index >= len(self.song.tracks):
                return {"ok": False, "error": "Invalid track index"}

            track = self.song.tracks[track_index]
            if device_index < 0 or device_index >= len(track.devices):
                return {"ok": False, "error": "Invalid device index"}

            track.delete_device(device_index)
            return {"ok": True, "message": "Device deleted"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def randomize_device_parameters(self, track_index, device_index):
        """Randomize all device parameters (delegates to randomize_device)

        See Also:
            Wiki: docs/wiki/tools/randomize_device_parameters.md

        Args:
            TODO: describe parameters.

        Returns:
            TODO: describe return value.

        Raises:
            TODO: exceptions raised."""
        return self.randomize_device(track_index, device_index)

    def randomize_device(self, track_index, device_index):
        """Randomize all parameters of a device

        See Also:
            Wiki: docs/wiki/tools/randomize_device.md

        Args:
            TODO: describe parameters.

        Returns:
            TODO: describe return value.

        Raises:
            TODO: exceptions raised."""
        try:
            if track_index < 0 or track_index >= len(self.song.tracks):
                return {"ok": False, "error": "Invalid track index"}

            track = self.song.tracks[track_index]
            if device_index < 0 or device_index >= len(track.devices):
                return {"ok": False, "error": "Invalid device index"}

            device = track.devices[device_index]
            randomized_count = 0

            for param in device.parameters:
                if hasattr(param, "is_enabled") and param.is_enabled and not param.is_quantized:
                    try:
                        param.value = random.uniform(float(param.min), float(param.max))
                        randomized_count += 1
                    except Exception:
                        pass

            return {
                "ok": True,
                "track_index": track_index,
                "device_index": device_index,
                "device_name": str(device.name),
                "randomized_parameters": randomized_count,
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}
