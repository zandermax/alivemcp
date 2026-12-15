"""
Master track device parameter tools: read, inspect, and set params on master chain devices.
"""

from ..core.params import param_display_text, param_info, param_value_items


class MixingMasterDevicesMixin:
    # ========================================================================
    # MASTER TRACK DEVICE PARAMETERS
    # ========================================================================

    def get_master_device_params(self, device_index):
        """Get all enriched parameter info for a device on the master track

        See Also:
            Wiki: docs/wiki/tools/get_master_device_params.md

        Args:
            device_index: 0-based device index on the master track.

        Returns:
            {"ok", "device_name", "count", "parameters"}; each parameter has index, name,
            raw_value, display_value, min, max, is_quantized, value_items.

        Raises:
            Nothing; errors are returned as {"ok": False, "error": ...}."""
        try:
            master = self.song.master_track
            if device_index < 0 or device_index >= len(master.devices):
                return {"ok": False, "error": "Invalid device index"}

            device = master.devices[device_index]
            params_info = [param_info(p, i) for i, p in enumerate(device.parameters)]

            return {
                "ok": True,
                "device_name": str(device.name),
                "count": len(params_info),
                "parameters": params_info,
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def set_master_device_param(self, device_index, param_index, value):
        """Set a parameter value on a device on the master track by index

        See Also:
            Wiki: docs/wiki/tools/set_master_device_param.md

        Args:
            device_index: 0-based device index on the master track.
            param_index: 0-based parameter index on the device.
            value: New value, clamped to the parameter's min/max.

        Returns:
            {"ok", "device_name", "param_name", "value"} with the value after setting.

        Raises:
            Nothing; errors are returned as {"ok": False, "error": ...}."""
        try:
            master = self.song.master_track
            if device_index < 0 or device_index >= len(master.devices):
                return {"ok": False, "error": "Invalid device index"}

            device = master.devices[device_index]
            if param_index < 0 or param_index >= len(device.parameters):
                return {"ok": False, "error": "Invalid parameter index"}

            param = device.parameters[param_index]
            clamped = max(float(param.min), min(float(param.max), float(value)))
            param.value = clamped
            return {
                "ok": True,
                "device_name": str(device.name),
                "param_name": str(param.name),
                "value": float(param.value),
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def set_master_device_param_by_name(self, device_index, param_name, value):
        """Set a master track device parameter by name.

        For quantized parameters, pass a string matching one of the value_items
        (e.g. "4:1"). For continuous parameters, pass a number — it will be
        clamped to the parameter's min/max range.
        Matches the first parameter whose name equals param_name.

        See Also:
            Wiki: docs/wiki/tools/set_master_device_param_by_name.md

        Args:
            device_index: 0-based device index on the master track.
            param_name: Exact parameter name.
            value: Number for continuous parameters, or a value_items label for quantized ones.

        Returns:
            {"ok", "device_name", "param_name", "value", "display_value"} after setting.

        Raises:
            Nothing; errors are returned as {"ok": False, "error": ...}."""
        try:
            master = self.song.master_track
            if device_index < 0 or device_index >= len(master.devices):
                return {"ok": False, "error": "Invalid device index"}

            device = master.devices[device_index]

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
                    "device_name": str(device.name),
                    "param_name": str(param.name),
                    "value": float(param.value),
                    "display_value": param_display_text(param),
                }

            return {"ok": False, "error": "Parameter '" + param_name + "' not found"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def get_master_device_param_info(self, device_index, param_name):
        """Get enriched info for a single master track device parameter by name.

        Matches the first parameter whose name equals param_name.

        See Also:
            Wiki: docs/wiki/tools/get_master_device_param_info.md

        Args:
            device_index: 0-based device index on the master track.
            param_name: Exact parameter name.

        Returns:
            {"ok", "device_name", "index", "name", "raw_value", "display_value", "min", "max",
            "is_quantized", "value_items"}.

        Raises:
            Nothing; errors are returned as {"ok": False, "error": ...}."""
        try:
            master = self.song.master_track
            if device_index < 0 or device_index >= len(master.devices):
                return {"ok": False, "error": "Invalid device index"}

            device = master.devices[device_index]

            for i, param in enumerate(device.parameters):
                if str(param.name) != param_name:
                    continue

                result = {"ok": True, "device_name": str(device.name)}
                result.update(param_info(param, i))
                return result

            return {"ok": False, "error": "Parameter '" + param_name + "' not found"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def get_master_chain_summary(self):
        """Get all devices on the master track with full enriched parameter lists

        See Also:
            Wiki: docs/wiki/tools/get_master_chain_summary.md

        Args:
            None.

        Returns:
            {"ok", "count", "devices"}; each device has index, name, class_name, is_active,
            and parameters in the get_master_device_params format.

        Raises:
            Nothing; errors are returned as {"ok": False, "error": ...}."""
        try:
            master = self.song.master_track
            devices = []

            for d_idx, device in enumerate(master.devices):
                params_info = [param_info(p, i) for i, p in enumerate(device.parameters)]

                devices.append(
                    {
                        "index": d_idx,
                        "name": str(device.name),
                        "class_name": str(device.class_name),
                        "is_active": device.is_active,
                        "parameters": params_info,
                    }
                )

            return {"ok": True, "count": len(devices), "devices": devices}
        except Exception as e:
            return {"ok": False, "error": str(e)}
