"""Unit tests for MCP AVD Server tools."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch, call

from mcp_avd_server.adb_wrapper import ADBWrapper, ADBCommandResult, ADBError
from mcp_avd_server.tools.list_devices import list_devices, DeviceInfo
from mcp_avd_server.tools.install_apk import install_apk, InstallResult
from mcp_avd_server.tools.launch_app import launch_app, LaunchResult
from mcp_avd_server.tools.screenshot import screenshot, ScreenshotResult
from mcp_avd_server.tools.logcat import logcat, LogcatResult


class MockADBWrapper:
    """Mock ADB wrapper for testing."""

    def __init__(self):
        self.commands: list[list[str]] = []
        self.responses: dict[str, ADBCommandResult] = {}
        self.next_response: ADBCommandResult | None = None

    def _run_command(self, *args: str, timeout: int = 30) -> ADBCommandResult:
        self.commands.append(list(args))
        if self.next_response:
            result = self.next_response
            self.next_response = None
            return result
        key = " ".join(args)
        return self.responses.get(key, ADBCommandResult(
            success=True,
            stdout="",
            stderr="",
            returncode=0,
        ))

    def run(self, *args: str, timeout: int = 30) -> str:
        result = self._run_command(*args, timeout=timeout)
        if not result.success:
            raise ADBError(
                f"Mock ADB error: {result.stderr}",
                command=" ".join(args),
                stdout=result.stdout,
                stderr=result.stderr,
            )
        return result.stdout

    def run_optional(self, *args: str, timeout: int = 30) -> ADBCommandResult:
        return self._run_command(*args, timeout=timeout)


class TestListDevices(unittest.TestCase):
    """Tests for list_devices tool."""

    def test_list_devices_empty(self) -> None:
        """Test listing devices when none are connected."""
        mock_adb = MockADBWrapper()
        mock_adb.responses = {
            "devices -l": ADBCommandResult(
                success=True,
                stdout="List of devices attached\n",
                stderr="",
                returncode=0,
            ),
        }
        
        with patch("mcp_avd_server.tools.list_devices.adb", mock_adb):
            devices = list_devices()
        
        self.assertEqual(devices, [])

    def test_list_devices_single(self) -> None:
        """Test listing a single connected device."""
        mock_adb = MockADBWrapper()
        mock_adb.responses = {
            "devices -l": ADBCommandResult(
                success=True,
                stdout=(
                    "List of devices attached\n"
                    "emulator-5554      device product:Pixel_6_API_34 "
                    "model:Pixel_6_API_34 device:emulator5554"
                ),
                stderr="",
                returncode=0,
            ),
        }
        
        with patch("mcp_avd_server.tools.list_devices.adb", mock_adb):
            devices = list_devices()
        
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].id, "emulator-5554")
        self.assertEqual(devices[0].state, "device")
        self.assertEqual(devices[0].product, "Pixel_6_API_34")
        self.assertEqual(devices[0].model, "Pixel_6_API_34")

    def test_list_devices_fallback(self) -> None:
        """Test fallback to non-verbose devices output."""
        mock_adb = MockADBWrapper()
        # First attempt with -l fails
        mock_adb.next_response = ADBCommandResult(
            success=False,
            stdout="",
            stderr="error",
            returncode=1,
        )
        # Fallback succeeds
        mock_adb.responses = {
            "devices": ADBCommandResult(
                success=True,
                stdout="List of devices attached\nemulator-5554\tdevice",
                stderr="",
                returncode=0,
            ),
        }
        
        with patch("mcp_avd_server.tools.list_devices.adb", mock_adb):
            devices = list_devices()
        
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].id, "emulator-5554")


class TestInstallAPK(unittest.TestCase):
    """Tests for install_apk tool."""

    def test_install_apk_success(self) -> None:
        """Test successful APK installation."""
        mock_adb = MockADBWrapper()
        mock_adb.responses = {
            "-s emulator-5554 install /path/to/app.apk": ADBCommandResult(
                success=True,
                stdout="Success",
                stderr="",
                returncode=0,
            ),
        }
        
        with patch("mcp_avd_server.tools.install_apk.adb", mock_adb):
            with patch(
                "mcp_avd_server.tools.install_apk._extract_package_from_apk",
                return_value="com.example.app",
            ):
                result = install_apk("emulator-5554", "/path/to/app.apk")
        
        self.assertTrue(result.success)
        self.assertEqual(result.package, "com.example.app")
        self.assertIn("successful", result.message.lower())

    def test_install_apk_failure(self) -> None:
        """Test failed APK installation."""
        mock_adb = MockADBWrapper()
        mock_adb.responses = {
            "-s emulator-5554 install /path/to/app.apk": ADBCommandResult(
                success=True,
                stdout="Failure [INSTALL_FAILED_INSUFFICIENT_STORAGE]",
                stderr="",
                returncode=0,
            ),
        }
        
        with patch("mcp_avd_server.tools.install_apk.adb", mock_adb):
            result = install_apk("emulator-5554", "/path/to/app.apk")
        
        self.assertFalse(result.success)
        self.assertIn("failed", result.message.lower())

    def test_install_apk_reinstall(self) -> None:
        """Test reinstall flag."""
        mock_adb = MockADBWrapper()
        mock_adb.responses = {
            "-s emulator-5554 install -r /path/to/app.apk": ADBCommandResult(
                success=True,
                stdout="Success",
                stderr="",
                returncode=0,
            ),
        }
        
        with patch("mcp_avd_server.tools.install_apk.adb", mock_adb):
            result = install_apk("emulator-5554", "/path/to/app.apk", reinstall=True)
        
        self.assertTrue(result.success)
        # Verify -r flag was used
        self.assertEqual(
            mock_adb.commands[-1],
            ["-s", "emulator-5554", "install", "-r", "/path/to/app.apk"],
        )


class TestLaunchApp(unittest.TestCase):
    """Tests for launch_app tool."""

    def test_launch_app_default(self) -> None:
        """Test launching app with default activity."""
        mock_adb = MockADBWrapper()
        mock_adb.responses = {
            "-s emulator-5554 shell am start com.example.app": ADBCommandResult(
                success=True,
                stdout="Starting: Intent { cmp=com.example.app/.MainActivity }",
                stderr="",
                returncode=0,
            ),
        }
        
        with patch("mcp_avd_server.tools.launch_app.adb", mock_adb):
            result = launch_app("emulator-5554", "com.example.app")
        
        self.assertTrue(result.success)
        self.assertEqual(result.package, "com.example.app")

    def test_launch_app_specific_activity(self) -> None:
        """Test launching specific activity."""
        mock_adb = MockADBWrapper()
        mock_adb.responses = {
            "-s emulator-5554 shell am start -n com.example.app/.SplashActivity":
                ADBCommandResult(
                    success=True,
                    stdout="Starting: Intent { cmp=com.example.app/.SplashActivity }",
                    stderr="",
                    returncode=0,
                ),
        }
        
        with patch("mcp_avd_server.tools.launch_app.adb", mock_adb):
            result = launch_app(
                "emulator-5554",
                "com.example.app",
                activity=".SplashActivity",
            )
        
        self.assertTrue(result.success)
        self.assertEqual(result.activity, ".SplashActivity")


class TestScreenshot(unittest.TestCase):
    """Tests for screenshot tool."""

    def test_screenshot_success(self) -> None:
        """Test successful screenshot capture."""
        # Mock the subprocess to return a valid PNG
        import base64
        mock_png = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100).decode("utf-8")
        
        mock_adb = MockADBWrapper()
        
        # Mock the binary screenshot capture
        with patch("mcp_avd_server.tools.screenshot.adb") as mock_adb_patch:
            with patch("subprocess.run") as mock_run:
                # First call for display size
                mock_run.return_value = MagicMock(
                    stdout="Display: 1080x2340",
                    stderr="",
                    returncode=0,
                )
                # Second call for actual screenshot
                mock_run.return_value = MagicMock(
                    stdout=base64.b64decode(mock_png),
                    stderr="",
                    returncode=0,
                )
                
                with patch("mcp_avd_server.tools.screenshot.adb", mock_adb):
                    result = screenshot("emulator-5554")
        
        self.assertTrue(result.success)
        self.assertEqual(result.format, "png")
        self.assertEqual(result.width, 1080)
        self.assertEqual(result.height, 2340)


class TestLogcat(unittest.TestCase):
    """Tests for logcat tool."""

    def test_logcat_success(self) -> None:
        """Test successful logcat retrieval."""
        import subprocess
        
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="I/System.out: Test line 1\nE/AndroidRuntime: Error\n",
                stderr="",
                returncode=0,
            )
            
            result = logcat("emulator-5554", lines=50)
        
        self.assertTrue(result.success)
        self.assertEqual(len(result.logs), 2)
        self.assertIn("Test line 1", result.logs[0])

    def test_logcat_with_filter(self) -> None:
        """Test logcat with filter specification."""
        import subprocess
        
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(
                stdout="I/com.rizzgo: App started",
                stderr="",
                returncode=0,
            )
            
            result = logcat(
                "emulator-5554",
                lines=10,
                filter_spec="com.rizzgo:I",
            )
        
        self.assertTrue(result.success)


if __name__ == "__main__":
    unittest.main()
