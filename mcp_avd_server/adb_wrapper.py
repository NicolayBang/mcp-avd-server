"""ADB command wrapper for AVD server.

Provides a clean interface for executing ADB commands with error handling
and result parsing.
"""

from __future__ import annotations

import subprocess
import re
from dataclasses import dataclass
from typing import NamedTuple


@dataclass
class ADBCommandResult:
    """Result of an ADB command execution."""

    success: bool
    stdout: str
    stderr: str
    returncode: int


class ADBError(RuntimeError):
    """Error raised when ADB command fails."""

    def __init__(self, message: str, command: str, stdout: str, stderr: str) -> None:
        super().__init__(message)
        self.command = command
        self.stdout = stdout
        self.stderr = stderr


class ADBWrapper:
    """Wrapper for ADB commands with error handling."""

    def __init__(self, adb_path: str = "adb") -> None:
        self.adb_path = adb_path

    def _run_command(self, *args: str, timeout: int = 30) -> ADBCommandResult:
        """Run an ADB command and return the result."""
        command = [self.adb_path, *args]
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            return ADBCommandResult(
                success=result.returncode == 0,
                stdout=result.stdout.strip(),
                stderr=result.stderr.strip(),
                returncode=result.returncode,
            )
        except subprocess.TimeoutExpired as e:
            return ADBCommandResult(
                success=False,
                stdout="",
                stderr=f"Command timed out after {timeout}s: {' '.join(command)}",
                returncode=-1,
            )
        except Exception as e:
            return ADBCommandResult(
                success=False,
                stdout="",
                stderr=str(e),
                returncode=-1,
            )

    def run(self, *args: str, timeout: int = 30) -> str:
        """Run ADB command and return stdout if successful.

        Args:
            *args: ADB command arguments (without 'adb' prefix)
            timeout: Command timeout in seconds

        Returns:
            Command stdout

        Raises:
            ADBError: If command fails
        """
        result = self._run_command(*args, timeout=timeout)
        if not result.success:
            raise ADBError(
                f"ADB command failed with return code {result.returncode}",
                command=" ".join(args),
                stdout=result.stdout,
                stderr=result.stderr,
            )
        return result.stdout

    def run_optional(self, *args: str, timeout: int = 30) -> ADBCommandResult:
        """Run ADB command without raising on failure.

        Args:
            *args: ADB command arguments (without 'adb' prefix)
            timeout: Command timeout in seconds

        Returns:
            ADBCommandResult with success status
        """
        return self._run_command(*args, timeout=timeout)


# Global ADB wrapper instance (can be replaced for testing)
adb = ADBWrapper()
