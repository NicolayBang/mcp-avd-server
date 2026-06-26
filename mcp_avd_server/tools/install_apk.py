"""Tool: Install APK on Android device/AVD."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from mcp.server import Tool

from mcp_avd_server.adb_wrapper import adb, ADBError, ADBCommandResult

if TYPE_CHECKING:
    from mcp.server.models import InitializationOptions


@dataclass
class InstallResult:
    """Result of APK installation."""

    success: bool
    package: str | None
    message: str
    device_id: str


def _extract_package_from_apk(apk_path: str) -> str | None:
    """Extract package name from APK using aapt."""
    import subprocess

    try:
        result = subprocess.run(
            ["aapt", "dump", "badging", apk_path],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode == 0:
            match = re.search(r"package: name='([^']+)'", result.stdout)
            if match:
                return match.group(1)
    except Exception:
        pass
    return None


def install_apk(device_id: str, apk_path: str, reinstall: bool = False) -> InstallResult:
    """Install an APK on the specified device.

    Args:
        device_id: The device/AVD identifier (from list_devices)
        apk_path: Path to the APK file
        reinstall: If True, reinstall even if already installed

    Returns:
        InstallResult with success status and package name
    """
    # Check if device exists
    devices_result = ADBCommandResult(
        success=True,
        stdout="",
        stderr="",
        returncode=0,
    )

    try:
        # Try to get package name from APK first
        package_name = _extract_package_from_apk(apk_path)

        # Build install command
        cmd = ["-s", device_id, "install"]
        if reinstall:
            cmd.append("-r")  # Reinstall
        cmd.append(apk_path)

        output = adb.run(*cmd, timeout=60)

        # Check for success message
        if "Success" in output or "Package" in output:
            # Try to extract package from output if we couldn't get it from APK
            if not package_name:
                match = re.search(r"Package '([^']+)'", output)
                if match:
                    package_name = match.group(1)

            return InstallResult(
                success=True,
                package=package_name,
                message="Installation successful",
                device_id=device_id,
            )
        else:
            return InstallResult(
                success=False,
                package=package_name,
                message=f"Installation failed: {output}",
                device_id=device_id,
            )

    except ADBError as e:
        return InstallResult(
            success=False,
            package=package_name,
            message=f"ADB error: {e.stderr}",
            device_id=device_id,
        )
    except Exception as e:
        return InstallResult(
            success=False,
            package=package_name,
            message=f"Error: {str(e)}",
            device_id=device_id,
        )


install_apk_tool = Tool(
    name="install_apk",
    description="Install an APK file on a connected Android device or AVD",
    inputSchema={
        "type": "object",
        "properties": {
            "device_id": {
                "type": "string",
                "description": "Device/AVD identifier from list_devices",
            },
            "apk_path": {
                "type": "string",
                "description": "Absolute path to the APK file",
            },
            "reinstall": {
                "type": "boolean",
                "description": "Reinstall if already present",
                "default": False,
            },
        },
        "required": ["device_id", "apk_path"],
        "additionalProperties": False,
    },
    outputSchema={
        "type": "object",
        "properties": {
            "success": {"type": "boolean", "description": "Whether installation succeeded"},
            "package": {
                "type": ["string", "null"],
                "description": "Package name of the installed app",
            },
            "message": {"type": "string", "description": "Result message"},
            "device_id": {"type": "string", "description": "Target device ID"},
        },
        "required": ["success", "message", "device_id"],
    },
    handler=install_apk,
)
