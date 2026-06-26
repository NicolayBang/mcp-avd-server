"""Tool: List connected Android devices/AVDs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from mcp.server import Tool

from mcp_avd_server.adb_wrapper import adb, ADBError

if TYPE_CHECKING:
    from mcp.server.models import InitializationOptions


@dataclass
class DeviceInfo:
    """Information about a connected Android device or AVD."""

    id: str
    model: str | None
    product: str | None
    device: str | None
    state: str  # "device", "offline", "unauthorized", "bootloader", etc.
    serial: str | None


def list_devices() -> list[DeviceInfo]:
    """List all connected Android devices and emulators.

    Returns:
        List of DeviceInfo objects for each connected device/AVD.
    """
    try:
        # Get raw device list from 'adb devices'
        raw_output = adb.run("devices", "-l")
    except ADBError:
        # Fallback to non-verbose output if -l fails on older ADB
        raw_output = adb.run("devices")

    devices = []
    for line in raw_output.strip().split("\n")[1:]:  # Skip header line
        line = line.strip()
        if not line:
            continue

        # Parse device line: "emulator-5554      device product:Pixel_6_API_34 model:Pixel_6_API_34 device:emulator5554"
        parts = line.split()
        if not parts:
            continue

        device_id = parts[0]
        state = parts[1] if len(parts) > 1 else "unknown"

        # Parse key-value pairs from verbose output
        model = None
        product = None
        device_name = None
        serial = None

        for part in parts[2:]:
            if ":" in part:
                key, value = part.split(":", 1)
                if key == "model":
                    model = value
                elif key == "product":
                    product = value
                elif key == "device":
                    device_name = value
                elif key == "serialno" or key == "serial":
                    serial = value

        devices.append(
            DeviceInfo(
                id=device_id,
                model=model,
                product=product,
                device=device_name,
                state=state,
                serial=serial,
            )
        )

    return devices


list_devices_tool = Tool(
    name="list_devices",
    description="List all connected Android devices and AVD emulators",
    inputSchema={
        "type": "object",
        "properties": {},
        "additionalProperties": False,
    },
    outputSchema={
        "type": "object",
        "properties": {
            "devices": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string", "description": "Device/AVD identifier"},
                        "model": {"type": ["string", "null"], "description": "Device model"},
                        "product": {"type": ["string", "null"], "description": "Product name"},
                        "device": {"type": ["string", "null"], "description": "Device type"},
                        "state": {"type": "string", "description": "Connection state"},
                        "serial": {"type": ["string", "null"], "description": "Serial number"},
                    },
                    "required": ["id", "state"],
                },
            },
            "count": {"type": "integer", "description": "Number of connected devices"},
        },
        "required": ["devices", "count"],
    },
    handler=list_devices,
)
