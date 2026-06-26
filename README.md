# MCP AVD Server

A Model Context Protocol (MCP) server for controlling Android Virtual Devices (AVDs) and physical devices via ADB. This enables AI agents like Mistral Vibe to interact with Android emulators and devices for testing and automation.

## Features

### MVP (Implemented)
- [x] List connected devices/AVDs
- [x] Install APK on device
- [x] Launch app by package name
- [x] Capture screenshot
- [x] Stream logcat logs

### Planned
- [ ] Tap screen coordinates
- [ ] Type text
- [ ] Swipe gestures
- [ ] Run instrumentation tests
- [ ] Dump UI hierarchy
- [ ] Set GPS location

## Prerequisites

- Python 3.10+
- [ADB](https://developer.android.com/studio/command-line/adb) installed and in PATH
- At least one running AVD or connected Android device
- MCP client (e.g., Mistral Vibe CLI)

## Quick Start

### 1. Install

```bash
# Clone the repo
cd /path/to/parent
git clone <repo-url> mcp-avd-server
cd mcp-avd-server

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -e .
```

### 2. Configure MCP Client

Add to your MCP client configuration:

```json
{
  "mcpServers": {
    "avd": {
      "command": "python",
      "args": ["-m", "mcp_avd_server"],
      "env": {
        "ADB_PATH": "adb"
      }
    }
  }
}
```

### 3. Verify Devices

```bash
# Check ADB is working
adb devices

# Start the MCP server (your client will do this automatically)
python -m mcp_avd_server
```

### 4. Use with AI Agent

```
User: "List all connected Android devices"
AI: Calls mcp_avd.list_devices()

User: "Install app-debug.apk on emulator-5554"
AI: Calls mcp_avd.install_apk(device_id="emulator-5554", apk_path="/path/to/app-debug.apk")
```

## Development

### Project Structure

```
mcp-avd-server/
├── mcp_avd_server/
│   ├── __init__.py
│   ├── server.py         # MCP server implementation
│   ├── adb_wrapper.py    # ADB command wrapper
│   └── tools/            # Individual MCP tools
│       ├── __init__.py
│       ├── list_devices.py
│       ├── install_apk.py
│       ├── launch_app.py
│       ├── screenshot.py
│       └── logcat.py
├── tests/
│   ├── __init__.py
│   └── test_tools.py
├── pyproject.toml
├── README.md
└── .gitignore
```

### Running Tests

```bash
# Unit tests (no device required)
pytest tests/

# Integration tests (require AVD)
pytest tests/ -m integration
```

## Tools Reference

### `list_devices() -> List[DeviceInfo]`
Returns list of all connected devices/AVDs with their state.

**Example:**
```python
devices = mcp_avd.list_devices()
# [{"id": "emulator-5554", "model": "Pixel_6_API_34", "status": "device"}]
```

### `install_apk(device_id: str, apk_path: str) -> InstallResult`
Installs an APK on the specified device.

**Example:**
```python
result = mcp_avd.install_apk("emulator-5554", "/path/to/app.apk")
# {"success": True, "package": "com.example.app"}
```

### `launch_app(device_id: str, package_name: str) -> LaunchResult`
Launches an app by its package name.

**Example:**
```python
result = mcp_avd.launch_app("emulator-5554", "com.rizzgo.android")
# {"success": True, "activity": ".MainActivity"}
```

### `screenshot(device_id: str) -> ScreenshotResult`
Captures a screenshot and returns it as base64-encoded PNG.

**Example:**
```python
result = mcp_avd.screenshot("emulator-5554")
# {"success": True, "image": "base64...", "format": "png", "width": 1080, "height": 2340}
```

### `logcat(device_id: str, lines: int = 50) -> LogcatResult`
Returns recent logcat output.

**Example:**
```python
result = mcp_avd.logcat("emulator-5554", lines=100)
# {"success": True, "logs": ["I/System.out: ...", ...]}
```

## License

MIT License
