"""Tool: Launch an app on Android device/AVD."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from mcp.server import Tool

from mcp_avd_server.adb_wrapper import adb, ADBError

if TYPE_CHECKING:
    from mcp.server.models import InitializationOptions


@dataclass
class LaunchResult:
    """Result of launching an app."""

    success: bool
    package: str
    activity: str | None
    message: str
    device_id: str


def launch_app(device_id: str, package_name: str, activity: str | None = None) -> LaunchResult:
    """Launch an app on the specified device.

    Args:
        device_id: The device/AVD identifier
        package_name: The app package name (e.g., com.rizzgo.android)
        activity: Optional specific activity to launch

    Returns:
        LaunchResult with success status
    """
    try:
        cmd = ["-s", device_id, "shell", "am", "start"]

        if activity:
            # Launch specific activity
            cmd.extend(["-n", f"{package_name}/{activity}"])
        else:
            # Launch default activity
            cmd.append(package_name)

        output = adb.run(*cmd, timeout=10)

        # Check for success indicators
        if "Starting: Intent" in output or "startActivity" in output.lower():
            return LaunchResult(
                success=True,
                package=package_name,
                activity=activity,
                message="App launched successfully",
                device_id=device_id,
            )
        else:
            return LaunchResult(
                success=False,
                package=package_name,
                activity=activity,
                message=f"Failed to launch: {output}",
                device_id=device_id,
            )

    except ADBError as e:
        return LaunchResult(
            success=False,
            package=package_name,
            activity=activity,
            message=f"ADB error: {e.stderr}",
            device_id=device_id,
        )
    except Exception as e:
        return LaunchResult(
            success=False,
            package=package_name,
            activity=activity,
            message=f"Error: {str(e)}",
            device_id=device_id,
        )


launch_app_tool = Tool(
    name="launch_app",
    description="Launch an Android app on a connected device or AVD",
    inputSchema={
        "type": "object",
        "properties": {
            "device_id": {
                "type": "string",
                "description": "Device/AVD identifier from list_devices",
            },
            "package_name": {
                "type": "string",
                "description": "App package name (e.g., com.rizzgo.android)",
            },
            "activity": {
                "type": ["string", "null"],
                "description": "Specific activity to launch (optional)",
                "default": None,
            },
        },
        "required": ["device_id", "package_name"],
        "additionalProperties": False,
    },
    outputSchema={
        "type": "object",
        "properties": {
            "success": {"type": "boolean", "description": "Whether launch succeeded"},
            "package": {"type": "string", "description": "Package name"},
            "activity": {
                "type": ["string", "null"],
                "description": "Launched activity (if specified)",
            },
            "message": {"type": "string", "description": "Result message"},
            "device_id": {"type": "string", "description": "Target device ID"},
        },
        "required": ["success", "package", "message", "device_id"],
    },
    handler=launch_app,
)
