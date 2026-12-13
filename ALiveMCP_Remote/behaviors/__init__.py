"""
Custom behaviors: features that run inside Live on their own, enabled by how a Set is built.

Each behavior is a class with NAME/SUMMARY/SETUP/CONTROLS metadata and tick/describe/rescan/instances
methods. The registry lists them; the host ticks them from update_display().
"""
