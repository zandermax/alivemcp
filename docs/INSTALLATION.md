# Installation Guide

## System Requirements

### Required Software

- Ableton Live 11.0+ or 12.0+ (Suite, Standard, or Intro editions)
- Python 3 bundled with Ableton Live (no separate install for the Remote Script)

### Supported Platforms

- macOS 10.13+
- Windows 10/11
- Linux (experimental)

## Installation Methods

### Method 1: Automated Setup (Recommended)

```bash
git clone https://github.com/zandermax/alivemcp.git
cd alivemcp
python3 install.py
```

`install.py` is an interactive script that handles every step with prompts
and approval gates. It will:

1. Auto-detect (or ask for) Ableton's Remote Scripts directory
2. Copy or symlink `ALiveMCP_Remote` into that directory
3. Register the MCP server with Claude Code or Claude Desktop
4. Configure git hooks for linting and testing (contributors)
5. Optionally install dev dependencies (`ruff`, `pytest`, `pytest-cov`)

Requires Python 3.10+ on your system (not Ableton's bundled Python).

### Method 2: Manual Installation

#### macOS

```bash
cp -r ALiveMCP_Remote ~/Music/Ableton/User\ Library/Remote\ Scripts/
```

#### Windows

Copy the `ALiveMCP_Remote` directory to:

```text
%USERPROFILE%\Documents\Ableton\User Library\Remote Scripts\
```

#### Linux

```bash
cp -r ALiveMCP_Remote ~/Music/Ableton/User\ Library/Remote\ Scripts/
```

## Post-Installation

### Verification

1. Restart Ableton Live completely (Quit and relaunch)

2. Verify TCP socket is listening on port 9004:

```bash
# macOS/Linux
lsof -i :9004

# Windows
netstat -an | findstr :9004
```

Expected output should show Ableton Live process listening on port 9004.

1. Run connection test:

```bash
python3 examples/test_connection.py
```

Expected output:

```text
Connection successful
Tool count: 230
Ableton version: 12
```

For a navigable wiki index of all tools see: [docs/wiki/INDEX.md](docs/wiki/INDEX.md)

### Troubleshooting

If the Remote Script does not load:

1. **Check file permissions**

   ```bash
   # macOS/Linux - ensure files are readable
   chmod -R 755 ~/Music/Ableton/User\ Library/Remote\ Scripts/ALiveMCP_Remote
   ```

2. **Verify file structure**

   ```text
   ALiveMCP_Remote/
   ├── __init__.py
   └── liveapi_tools.py
   ```

3. **Check Ableton Live log**
   - macOS: `~/Library/Preferences/Ableton/Live */Log.txt`
   - Windows: `%APPDATA%\Ableton\Live *\Preferences\Log.txt`

   Search for "ALiveMCP" or errors related to Remote Scripts.

4. **Python compatibility**
   - Live bundles its own Python 3; `health_check` reports the exact version
   - Keep modifications 3.7-compatible for Live 11 (no walrus operator, positional-only params, etc.)

## Network Configuration

### Firewall Settings

The Remote Script binds to `127.0.0.1:9004` (localhost only by default). For remote access:

1. Modify `__init__.py` line ~80:

   ```python
   self.server_socket.bind(('0.0.0.0', 9004))  # Allow external connections
   ```

2. Configure firewall to allow TCP port 9004

**Security Warning:** Exposing port 9004 to external networks allows remote control of Ableton Live. Implement authentication if enabling remote access.

### Port Configuration

To change the default port (9004):

1. Edit `__init__.py` line ~80:

   ```python
   self.server_socket.bind(('127.0.0.1', YOUR_PORT))
   ```

2. Update client code to connect to new port

## Uninstallation

### macOS/Linux

```bash
rm -rf ~/Music/Ableton/User\ Library/Remote\ Scripts/ALiveMCP_Remote
```

### Windows

Delete the directory:

```text
%USERPROFILE%\Documents\Ableton\User Library\Remote Scripts\ALiveMCP_Remote
```

## Upgrade Procedure

1. Backup existing installation:

   ```bash
   cp -r ~/Music/Ableton/User\ Library/Remote\ Scripts/ALiveMCP_Remote \
         ~/Music/Ableton/User\ Library/Remote\ Scripts/ALiveMCP_Remote.backup
   ```

2. Pull latest changes:

   ```bash
   git pull origin main
   ```

3. Run the setup script:

   ```bash
   python3 install.py
   ```

4. Restart Ableton Live

## Development Installation

For development and debugging:

1. Clone repository:

   ```bash
   git clone https://github.com/zandermax/alivemcp.git
   cd alivemcp
   ```

2. Create symlink to Remote Scripts directory:

   ```bash
   # macOS/Linux
   ln -s $(pwd)/ALiveMCP_Remote \
         ~/Music/Ableton/User\ Library/Remote\ Scripts/ALiveMCP_Remote
   ```

3. Edit files in repository, changes take effect after Ableton restart

## Platform-Specific Notes

### macOS

- Gatekeeper may block execution initially
- Remote Scripts directory created on first Ableton launch
- Check Console.app for system-level errors

### Windows

- Some antivirus software may flag socket connections
- Ensure Windows Defender allows Python.exe network access
- Use absolute paths (avoid `~` shorthand)

### Linux

- WINE/Ableton Live compatibility varies
- May require manual MIDI/Audio driver configuration
- Remote Scripts path may differ based on installation method
