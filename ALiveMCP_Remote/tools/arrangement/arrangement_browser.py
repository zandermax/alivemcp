"""
Browser operations: browse devices, plugins, and browser category items.

Single responsibility: Live browser inspection tools.

Color getters (get_clip_color, get_track_color) live in clips_properties.py
and tracks_core.py respectively.
"""


class ArrangementBrowserMixin:
    # ========================================================================
    # BROWSER OPERATIONS
    # ========================================================================

    def browse_devices(self):
        """Get list of available devices from browser

        See Also:
            Wiki: docs/wiki/tools/browse_devices.md

        Args:
            TODO: describe parameters.

        Returns:
            TODO: describe return value.

        Raises:
            TODO: exceptions raised."""
        try:
            device_types = [
                "Instrument",
                "Audio Effect",
                "MIDI Effect",
                "Drum Rack",
                "Instrument Rack",
                "Effect Rack",
            ]
            return {"ok": True, "device_types": device_types, "count": len(device_types)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def browse_plugins(self, plugin_type="vst"):
        """Browse available plugins (VST, AU, etc.)

        See Also:
            Wiki: docs/wiki/tools/browse_plugins.md

        Args:
            TODO: describe parameters.

        Returns:
            TODO: describe return value.

        Raises:
            TODO: exceptions raised."""
        try:
            return {
                "ok": True,
                "message": "Plugin browsing via LiveAPI is limited",
                "plugin_type": plugin_type,
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def _find_browser_item(self, device_name, category=None):
        """Search browser category trees for a BrowserItem by name.

        Returns (item, None) on success, (None, error_string) on failure.
        Exact match wins; falls back to unique substring match.
        """
        import Live

        browser = Live.Application.get_application().browser
        roots = {
            "audio_effects": browser.audio_effects,
            "instruments": browser.instruments,
            "midi_effects": browser.midi_effects,
            "drums": browser.drums,
            "sounds": browser.sounds,
            "user_library": browser.user_library,
            "plugins": browser.plugins,
        }

        if category and category in roots:
            search_order = [roots[category]] + [v for k, v in roots.items() if k != category]
        else:
            search_order = list(roots.values())

        name_lower = device_name.lower()
        exact, partial = [], []

        def _search(node):
            if getattr(node, "is_loadable", False):
                node_name = node.name.lower()
                if node_name == name_lower:
                    exact.append(node)
                elif name_lower in node_name:
                    partial.append(node)
            if getattr(node, "is_folder", False):
                for child in getattr(node, "children", []):
                    _search(child)

        for root in search_order:
            for child in getattr(root, "children", []):
                _search(child)
            if exact:
                return exact[0], None

        if exact:
            return exact[0], None
        if len(partial) == 1:
            return partial[0], None
        if len(partial) == 0:
            return None, f"Device '{device_name}' not found in browser"
        near = [m.name for m in partial[:5]]
        return None, f"Ambiguous name '{device_name}'. Matches: {near}"

    def load_device_from_browser(self, track_index, device_name, category=None):
        """Load a device from the Live browser onto a track by name.

        See Also:
            Wiki: docs/wiki/tools/load_device_from_browser.md

        Args:
            track_index: 0-based track index.
            device_name: Case-insensitive device name (exact or unique substring).
            category: Optional browser category hint — one of "audio_effects",
                "instruments", "midi_effects", "drums", "sounds",
                "user_library", "plugins". Falls back to all categories if
                the device is not found in the hinted category.

        Returns:
            {"ok": true, "device_index": N, "device_name": "...", "class_name": "..."}

        Raises:
            Returns {"ok": false, "error": "..."} for all failure cases."""
        try:
            if track_index < 0 or track_index >= len(self.song.tracks):
                return {"ok": False, "error": "Invalid track index"}
            return self._load_browser_device_onto(
                self.song.tracks[track_index], device_name, category
            )
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def add_master_device(self, device_name, category=None):
        """Load a device from the Live browser onto the master track by name.

        See Also:
            Wiki: docs/wiki/tools/custom/add_master_device.md

        Args:
            device_name: Case-insensitive device name (exact or unique substring).
            category: Optional browser category hint, as for load_device_from_browser.

        Returns:
            {"ok": true, "device_index": N, "device_name": "...", "class_name": "..."}

        Raises:
            Returns {"ok": false, "error": "..."} for all failure cases."""
        try:
            return self._load_browser_device_onto(self.song.master_track, device_name, category)
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def _load_browser_device_onto(self, track, device_name, category):
        """Find a browser item by name and load it onto the given track object.

        browser.load_item targets the selected track, so the track is selected
        first. Success is confirmed by the track's device count growing; the new
        device is the last one in the chain."""
        import Live

        browser = Live.Application.get_application().browser
        if not hasattr(browser, "load_item"):
            return {
                "ok": False,
                "error": "browser.load_item not available in this Live version",
            }

        item, error = self._find_browser_item(device_name, category)
        if error:
            return {"ok": False, "error": error}

        if not getattr(item, "is_loadable", False):
            return {
                "ok": False,
                "error": f"Browser item '{item.name}' is not loadable",
            }

        self.song.view.selected_track = track
        device_count_before = len(track.devices)

        browser.load_item(item)

        device_count_after = len(track.devices)
        if device_count_after <= device_count_before:
            return {"ok": False, "error": "load_item called but no device was added"}

        new_device = track.devices[device_count_after - 1]
        return {
            "ok": True,
            "device_index": device_count_after - 1,
            "device_name": str(new_device.name),
            "class_name": str(new_device.class_name),
        }

    def get_browser_items(self, category="devices"):
        """Get browser items by category

        See Also:
            Wiki: docs/wiki/tools/get_browser_items.md

        Args:
            TODO: describe parameters.

        Returns:
            TODO: describe return value.

        Raises:
            TODO: exceptions raised."""
        try:
            categories = ["devices", "plugins", "instruments", "audio_effects", "midi_effects"]
            return {
                "ok": True,
                "category": category,
                "available_categories": categories,
                "message": "Browser item enumeration is limited in LiveAPI",
            }
        except Exception as e:
            return {"ok": False, "error": str(e)}
