"""
ALiveMCP Remote Script - Thread-Safe Socket Server for LiveAPI Communication
Ableton Live Remote Script that receives commands via TCP port 9004
and executes LiveAPI operations in the main thread using a queue-based approach.

Author: Claude Code
License: GPL-3.0
"""

__version__ = "1.10.0"

import socket  # noqa: F401 - re-exported so tests can patch ALiveMCP_Remote.socket
import threading
import traceback

try:
    import Queue as queue  # Python 2
except ImportError:
    import queue  # Python 3

from .behaviors.host import BehaviorHost
from .constants import MAX_COMMANDS_PER_TICK, PORT
from .liveapi_tools import LiveAPITools
from .socket_server import SocketServerMixin
from .tick_meter import TickMeter
from .tools.core.builtin import PARAM_ALIASES


class ALiveMCP(SocketServerMixin):
    """
    Main Remote Script class loaded by Ableton Live

    Uses a queue-based approach to ensure thread safety:
    1. Socket threads receive commands and add them to command_queue
    2. update_display() (main thread) processes commands from queue
    3. Results are put in response_queue for socket threads to retrieve
    """

    def __init__(self, c_instance):
        """
        Initialize the Remote Script

        Args:
            c_instance: The ControlSurface instance provided by Live
        """
        self.c_instance = c_instance
        self.song = c_instance.song()

        self.tools = LiveAPITools(self.song, self.c_instance)
        self.tools._command_queue = None  # set after queue creation below

        self.command_queue = queue.Queue()
        self.response_queues = {}
        self.request_counter = 0
        self.request_lock = threading.Lock()

        self.tools._command_queue = self.command_queue

        # Custom behaviors (e.g. Glide), ticked from update_display and reported by tools
        self.behaviors = BehaviorHost(self.song, self.log)
        self.tools._behavior_host = self.behaviors

        # Measures the real update_display() rate (reported by get_tick_rate)
        self.tick_meter = TickMeter()
        self.tools._tick_meter = self.tick_meter

        self.socket_server = None
        self.socket_thread = None
        self.running = False

        self.start_socket_server()

        self.log("ALiveMCP Remote Script initialized (Queue-based, Thread-Safe)")
        self.log("Socket server listening on port " + str(PORT))

    def log(self, message):
        """Log message to Ableton's Log.txt"""
        self.c_instance.log_message("[ALiveMCP] " + str(message))

    def _process_command(self, command):
        """
        Process a JSON command and return JSON response.
        THIS RUNS IN THE MAIN THREAD (called from update_display).

        Uses getattr-based dispatch: action names map directly to method names
        on self.tools, and all remaining command keys are passed as **kwargs.
        """
        try:
            action = command.get("action", "")

            method = getattr(self.tools, action, None)
            if method is None:
                return {
                    "ok": False,
                    "error": "Unknown action: " + action,
                    "available_actions": self.tools.get_available_tools(),
                }

            params = {k: v for k, v in command.items() if k != "action"}
            action_aliases = PARAM_ALIASES.get(action, {})
            params = {action_aliases.get(k, k): v for k, v in params.items()}
            return method(**params)

        except Exception as e:
            self.log("ERROR processing command: " + str(e))
            self.log(traceback.format_exc())
            return {"ok": False, "error": str(e), "traceback": traceback.format_exc()}

    def update_display(self):
        """
        Called by Ableton Live on each tick to update displays.
        RUNS IN MAIN THREAD - safe to call LiveAPI here.

        Processes commands from the queue to ensure thread safety.
        """
        self.tick_meter.mark()
        commands_processed = 0

        while commands_processed < MAX_COMMANDS_PER_TICK:
            try:
                request_id, command = self.command_queue.get_nowait()
                response = self._process_command(command)

                if request_id in self.response_queues:
                    self.response_queues[request_id].put(response)

                commands_processed += 1

            except queue.Empty:
                break
            except Exception as e:
                self.log("Error in update_display: " + str(e))
                break

        self.behaviors.tick()

    def connect_script_instances(self, instanciated_scripts):
        """Required by Ableton's Remote Script API"""
        pass

    def can_lock_to_devices(self):
        """Required by Ableton's Remote Script API"""
        return False

    def refresh_state(self):
        """Required by Ableton's Remote Script API"""
        pass

    def build_midi_map(self, midi_map_handle):
        """Required by Ableton's Remote Script API"""
        pass

    def disconnect(self):
        """Called when the script is unloaded"""
        self.log("Shutting down ALiveMCP Remote Script...")
        self.running = False

        if self.socket_server:
            try:
                self.socket_server.close()
            except Exception:
                pass

        self.log("ALiveMCP Remote Script stopped")


# Required entry points for Ableton
def create_instance(c_instance):
    """Factory function called by Live to create the script instance"""
    return ALiveMCP(c_instance)
