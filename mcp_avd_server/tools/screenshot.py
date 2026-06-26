"""Tool: Capture screenshot from Android device/AVD."""

from __future__ import annotations

import base64
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from mcp.server import Tool

from mcp_avd_server.adb_wrapper import adb, ADBError

if TYPE_CHECKING:
    from mcp.server.models import InitializationOptions


@dataclass
class ScreenshotResult:
    """Result of screenshot capture."""

    success: bool
    image: str | None  # Base64-encoded PNG
    format: str | None  # "png"
    width: int | None
    height: int | None
    message: str
    device_id: str


def screenshot(device_id: str, output_path: str | None = None) -> ScreenshotResult:
    """Capture a screenshot from the device.

    Args:
        device_id: The device/AVD identifier
        output_path: Optional path to save screenshot locally

    Returns:
        ScreenshotResult with base64-encoded image
    """
    try:
        # Capture screenshot to device
        adb.run("-s", device_id, "exec-out", "screencap", "-p", timeout=10)

        # Get the raw PNG data
        result = adb.run_optional("-s", device_id, "exec-out", "screencap", "-p")
        if not result.success or not result.stdout:
            return ScreenshotResult(
                success=False,
                image=None,
                format=None,
                width=None,
                height=None,
                message="Failed to capture screenshot",
                device_id=device_id,
            )

        # Get screen dimensions
        display_output = adb.run("-s", device_id, "shell", "dumpsys", "display")
        width, height = _parse_display_size(display_output)

        # Encode as base64
        image_data = result.stdout.encode("utf-8")
        # Check if it's already raw binary or base64
        if result.stdout.startswith("iVBOR"):
            # Already looks like base64 PNG
            image_base64 = result.stdout
        else:
            # It's raw binary, need to encode
            # The stdout from exec-out screencap is actually raw bytes, but subprocess
            # captures it as text. We need to handle this differently.
            import base64
            # Re-run with binary capture
            import subprocess
            cmd = ["adb", "-s", device_id, "exec-out", "screencap", "-p"]
            proc = subprocess.run(cmd, capture_output=True, timeout=10)
            image_base64 = base64.b64encode(proc.stdout).decode("utf-8")

        # Save to file if requested
        if output_path:
            try:
                import base64
                with open(output_path, "wb") as f:
                    f.write(base64.b64decode(image_base64))
            except Exception as e:
                # Non-critical, just log
                pass

        return ScreenshotResult(
            success=True,
            image=image_base64,
            format="png",
            width=width,
            height=height,
            message="Screenshot captured successfully",
            device_id=device_id,
        )

    except ADBError as e:
        return ScreenshotResult(
            success=False,
            image=None,
            format=None,
            width=None,
            height=None,
            message=f"ADB error: {e.stderr}",
            device_id=device_id,
        )
    except Exception as e:
        return ScreenshotResult(
            success=False,
            image=None,
            format=None,
            width=None,
            height=None,
            message=f"Error: {str(e)}",
            device_id=device_id,
        )


def _parse_display_size(display_output: str) -> tuple[int, int]:
    """Parse display dimensions from dumpsys display output."""
    # Look for patterns like "1080x2340" or "mCurrentDisplayRect=(0,0,1080,2340)"
    match = re.search(r"(\d+)x(\d+)", display_output)
    if match:
        return int(match.group(1)), int(match.group(2))

    match = re.search(r"mCurrentDisplayRect=\(0,0,(\d+),(\d+)\)", display_output)
    if match:
        return int(match.group(1)), int(match.group(2))

    # Default fallback
    return 1080, 2340


screenshot_tool = Tool(
    name="screenshot",
    description="Capture a screenshot from an Android device or AVD",
    inputSchema={
        "type": "object",
        "properties": {
            "device_id": {
                "type": "string",
                "description": "Device/AVD identifier from list_devices",
            },
            "output_path": {
                "type": ["string", "null"],
                "description": "Optional local path to save screenshot",
                "default": None,
            },
        },
        "required": ["device_id"],
        "additionalProperties": False,
    },
    outputSchema={
        "type": "object",
        "properties": {
            "success": {"type": "boolean", "description": "Whether capture succeeded"},
            "image": {
                "type": ["string", "null"],
                "description": "Base64-encoded PNG image",
            },
            "format": {"type": ["string", "null"], "description": "Image format"},
            "width": {"type": ["integer", "null"], "description": "Screenshot width"},
            "height": {"type": ["integer", "null"], "description": "Screenshot height"},
            "message": {"type": "string", "description": "Result message"},
            "device_id": {"type": "string", "description": "Target device ID"},
        },
        "required": ["success", "message", "device_id"],
    },
    handler=screenshot,
)
