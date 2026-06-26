"""MCP AVD Server - Main server implementation.

This server exposes Android AVD/ADB functionality via the Model Context Protocol,
enabling AI agents to control Android devices and emulators for testing.
"""

from __future__ import annotations

import logging
import os
from typing import TYPE_CHECKING

from mcp.server import Server
from mcp.server.models import InitializationOptions

from mcp_avd_server.adb_wrapper import ADBWrapper, adb

if TYPE_CHECKING:
    pass

# Import tools
from mcp_avd_server.tools import (
    list_devices_tool,
    install_apk_tool,
    launch_app_tool,
    screenshot_tool,
    logcat_tool,
)

logger = logging.getLogger(__name__)


class AVDServer(Server):
    """MCP server for Android AVD/ADB control."""

    def __init__(self, adb_path: str | None = None) -> None:
        """Initialize the AVD MCP server.

        Args:
            adb_path: Custom path to ADB binary. Defaults to 'adb' (from PATH).
        """
        # Configure ADB wrapper
        global adb
        if adb_path:
            adb = ADBWrapper(adb_path=adb_path)
        else:
            # Check for ADB_PATH environment variable
            adb_path = os.environ.get("ADB_PATH", "adb")
            adb = ADBWrapper(adb_path=adb_path)

        # Initialize MCP server
        super().__init__(
            name="avd-controller",
            version="0.1.0",
            description="MCP server for controlling Android AVDs and devices via ADB",
        )

        # Register tools
        self.register_tool(list_devices_tool)
        self.register_tool(install_apk_tool)
        self.register_tool(launch_app_tool)
        self.register_tool(screenshot_tool)
        self.register_tool(logcat_tool)

        logger.info(f"AVD MCP server initialized with ADB path: {adb_path}")


def main() -> None:
    """Entry point for running the MCP AVD server."""
    import argparse

    parser = argparse.ArgumentParser(
        description="MCP AVD Server - Android device control via MCP"
    )
    parser.add_argument(
        "--adb-path",
        type=str,
        default=None,
        help="Path to ADB binary (default: from PATH or ADB_PATH env)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )

    args = parser.parse_args()

    # Configure logging
    if args.verbose:
        logging.basicConfig(
            level=logging.DEBUG,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )
    else:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )

    # Create and run server
    server = AVDServer(adb_path=args.adb_path)
    logger.info("Starting AVD MCP server...")
    logger.info(f"ADB path: {args.adb_path or os.environ.get('ADB_PATH', 'adb')}")

    try:
        server.run()
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
        raise


if __name__ == "__main__":
    main()
