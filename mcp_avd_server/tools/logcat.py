"""Tool: Stream logcat logs from Android device/AVD."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from mcp.server import Tool

from mcp_avd_server.adb_wrapper import adb, ADBError

if TYPE_CHECKING:
    from mcp.server.models import InitializationOptions


@dataclass
class LogcatResult:
    """Result of logcat capture."""

    success: bool
    logs: list[str]
    message: str
    device_id: str


def logcat(device_id: str, lines: int = 50, clear: bool = False, filter_spec: str | None = None) -> LogcatResult:
    """Get logcat logs from the device.

    Args:
        device_id: The device/AVD identifier
        lines: Maximum number of lines to return
        clear: Clear the logcat buffer before reading
        filter_spec: Optional logcat filter (e.g., "com.rizzgo:android:I")

    Returns:
        LogcatResult with recent logs
    """
    try:
        cmd = ["-s", device_id, "logcat"]

        if clear:
            cmd.append("-c")

        if filter_spec:
            cmd.extend(["--pid=all", filter_spec])
        else:
            cmd.append("-d")  # Dump and exit

        # Add line limit
        cmd.extend(["|", "head", "-n", str(lines)])

        # Use shell=True for the pipe
        import subprocess
        full_cmd = " ".join(cmd)
        result = subprocess.run(
            full_cmd,
            shell=True,
            capture_output=True,
            text=True,
            timeout=10,
        )

        if result.returncode != 0:
            return LogcatResult(
                success=False,
                logs=[],
                message=f"logcat failed: {result.stderr}",
                device_id=device_id,
            )

        log_lines = result.stdout.strip().split("\n") if result.stdout else []

        return LogcatResult(
            success=True,
            logs=log_lines[-lines:] if lines > 0 else log_lines,
            message=f"Retrieved {len(log_lines)} log lines",
            device_id=device_id,
        )

    except ADBError as e:
        return LogcatResult(
            success=False,
            logs=[],
            message=f"ADB error: {e.stderr}",
            device_id=device_id,
        )
    except Exception as e:
        return LogcatResult(
            success=False,
            logs=[],
            message=f"Error: {str(e)}",
            device_id=device_id,
        )


logcat_tool = Tool(
    name="logcat",
    description="Get logcat logs from an Android device or AVD",
    inputSchema={
        "type": "object",
        "properties": {
            "device_id": {
                "type": "string",
                "description": "Device/AVD identifier from list_devices",
            },
            "lines": {
                "type": "integer",
                "description": "Maximum number of lines to return",
                "default": 50,
                "minimum": 1,
                "maximum": 1000,
            },
            "clear": {
                "type": "boolean",
                "description": "Clear logcat buffer before reading",
                "default": False,
            },
            "filter_spec": {
                "type": ["string", "null"],
                "description": "Logcat filter specification (e.g., 'tag:priority')",
                "default": None,
            },
        },
        "required": ["device_id"],
        "additionalProperties": False,
    },
    outputSchema={
        "type": "object",
        "properties": {
            "success": {"type": "boolean", "description": "Whether logcat succeeded"},
            "logs": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of log lines",
            },
            "message": {"type": "string", "description": "Result message"},
            "device_id": {"type": "string", "description": "Target device ID"},
        },
        "required": ["success", "logs", "message", "device_id"],
    },
    handler=logcat,
)
