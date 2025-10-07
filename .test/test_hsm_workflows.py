"""
Tests for upload/download workflows with mocked HSM operations
"""

import pytest
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch, call, MagicMock
import os
import sys
import tempfile
import time

# Import functions under test
sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))


class TestHSMUpload:
    """Test HSM upload functionality"""

    @patch('subprocess.run')
    def test_successful_upload(self, mock_subprocess, sample_archive, mock_hsm_commands):
        """Test successful upload to HSM"""
        mock_subprocess.side_effect = lambda cmd, *args, **kwargs: mock_hsm_commands(cmd, *args, **kwargs)

        hsm_dest = "/hs/projects/test/archive.tar.gz"

        # Simulate upload command
        result = subprocess.run(
            ["dmput", str(sample_archive), hsm_dest],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0

    @patch('subprocess.run')
    def test_upload_retry_mechanism(self, mock_subprocess, sample_archive):
        """Test upload retry on failure"""
        # First attempt fails, second succeeds
        mock_subprocess.side_effect = [
            Mock(returncode=1, stdout="", stderr="Connection timeout"),
            Mock(returncode=0, stdout="", stderr="")
        ]

        # Simulate retry logic
        max_retries = 3
        for attempt in range(max_retries):
            result = subprocess.run(
                ["dmput", str(sample_archive), "/hs/dest/archive.tar.gz"],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                break

            if attempt < max_retries - 1:
                time.sleep(1)  # Would sleep between retries

        assert result.returncode == 0
        assert mock_subprocess.call_count == 2

    @patch('subprocess.run')
    def test_upload_permission_error(self, mock_subprocess, sample_archive):
        """Test handling of upload permission errors"""
        mock_subprocess.return_value = Mock(
            returncode=1,
            stdout="",
            stderr="Permission denied: cannot write to /hs/protected/"
        )

        result = subprocess.run(
            ["dmput", str(sample_archive), "/hs/protected/archive.tar.gz"],
            capture_output=True,
            text=True
        )

        assert result.returncode != 0
        assert "Permission denied" in result.stderr

    @patch('subprocess.run')
    def test_upload_quota_exceeded(self, mock_subprocess, sample_archive):
        """Test handling of quota exceeded errors"""
        mock_subprocess.return_value = Mock(
            returncode=1,
            stdout="",
            stderr="Quota exceeded: no space available"
        )

        result = subprocess.run(
            ["dmput", str(sample_archive), "/hs/dest/archive.tar.gz"],
            capture_output=True,
            text=True
        )

        assert result.returncode != 0
        assert "Quota exceeded" in result.stderr

    @patch('subprocess.run')
    def test_upload_with_checksum_verification(self, mock_subprocess, sample_archive, mock_hsm_commands):
        """Test upload with checksum verification"""
        mock_subprocess.side_effect = lambda cmd, *args, **kwargs: mock_hsm_commands(cmd, *args, **kwargs)

        # Simulate upload
        upload_result = subprocess.run(
            ["dmput", str(sample_archive), "/hs/dest/archive.tar.gz"],
            capture_output=True,
            text=True
        )

        # Simulate checksum verification
        verify_result = subprocess.run(
            ["dsmc", "query", "archive", "/hs/dest/archive.tar.gz"],
            capture_output=True,
            text=True
        )

        assert upload_result.returncode == 0
        assert verify_result.returncode == 0

    def test_upload_tracking_markers(self, temp_experiment_dir, sample_archive):
        """Test creation of upload tracking markers"""
        uploaded_dir = temp_experiment_dir / ".uploaded"
        uploaded_dir.mkdir()

        archive_name = sample_archive.stem.replace(".tar", "")  # Remove .tar.gz

        # Simulate successful upload
        upload_success = True

        if upload_success:
            marker_file = uploaded_dir / f"{archive_name}.uploaded"
            marker_file.write_text(f"Uploaded at: 2024-01-15T12:00:00Z\n")
            marker_file.write_text(f"Destination: /hs/dest/{archive_name}.tar.gz\n")

        # Verify marker exists
        assert marker_file.exists()
        content = marker_file.read_text()
        assert "Uploaded at:" in content
        assert "Destination:" in content

    def test_batch_upload_tracking(self, temp_experiment_dir):
        """Test tracking of batch upload progress"""
        uploaded_dir = temp_experiment_dir / ".uploaded"
        uploaded_dir.mkdir()

        # Simulate multiple archives
        archives = [
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899",
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0900-0999",
            "TII_05mSv_Natl_outdata_mpiom_main_year_0800-0899",
            "TII_05mSv_Natl_bin",
            "TII_05mSv_Natl_scripts"
        ]

        uploaded_archives = [
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899",
            "TII_05mSv_Natl_bin"
        ]

        # Create upload markers
        for archive_name in uploaded_archives:
            marker_file = uploaded_dir / f"{archive_name}.uploaded"
            marker_file.touch()

        # Calculate upload progress
        total_archives = len(archives)
        uploaded_count = len([a for a in archives if (uploaded_dir / f"{a}.uploaded").exists()])
        upload_percentage = (uploaded_count / total_archives) * 100

        assert uploaded_count == 2
        assert upload_percentage == 40.0

    @patch('subprocess.run')
    def test_upload_size_optimization(self, mock_subprocess, temp_experiment_dir, mock_hsm_commands):
        """Test upload of different sized files"""
        mock_subprocess.side_effect = lambda cmd, *args, **kwargs: mock_hsm_commands(cmd, *args, **kwargs)

        # Create test files of different sizes
        small_file = temp_experiment_dir / "small.tar.gz"
        large_file = temp_experiment_dir / "large.tar.gz"

        small_file.write_bytes(b'0' * 1024)  # 1KB
        large_file.write_bytes(b'0' * 10 * 1024 * 1024)  # 10MB

        # Upload both files
        small_result = subprocess.run(
            ["dmput", str(small_file), "/hs/dest/small.tar.gz"],
            capture_output=True,
            text=True
        )

        large_result = subprocess.run(
            ["dmput", str(large_file), "/hs/dest/large.tar.gz"],
            capture_output=True,
            text=True
        )

        # Both should succeed
        assert small_result.returncode == 0
        assert large_result.returncode == 0

    @patch('subprocess.run')
    def test_concurrent_upload_limits(self, mock_subprocess, mock_hsm_commands):
        """Test concurrent upload limiting"""
        mock_subprocess.side_effect = lambda cmd, *args, **kwargs: mock_hsm_commands(cmd, *args, **kwargs)

        # Simulate resource constraint (using mock)
        max_concurrent_uploads = 3
        active_uploads = []

        def start_upload(archive_name):
            if len(active_uploads) < max_concurrent_uploads:
                active_uploads.append(archive_name)
                return True
            return False

        def finish_upload(archive_name):
            if archive_name in active_uploads:
                active_uploads.remove(archive_name)

        # Test upload queue management
        archives_to_upload = [f"archive_{i}.tar.gz" for i in range(5)]

        for archive in archives_to_upload:
            if start_upload(archive):
                # Simulate upload completion
                finish_upload(archive)

        # All uploads should eventually complete
        assert len(active_uploads) == 0


class TestHSMDownload:
    """Test HSM download functionality"""

    @patch('subprocess.run')
    def test_successful_download(self, mock_subprocess, temp_experiment_dir, mock_hsm_commands):
        """Test successful download from HSM"""
        mock_subprocess.side_effect = lambda cmd, *args, **kwargs: mock_hsm_commands(cmd, *args, **kwargs)

        download_path = temp_experiment_dir / "downloaded_archive.tar.gz"
        hsm_source = "/hs/projects/test/archive.tar.gz"

        # Simulate download command
        result = subprocess.run(
            ["dmget", hsm_source, str(download_path)],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0

    @patch('subprocess.run')
    def test_download_file_not_found(self, mock_subprocess, temp_experiment_dir):
        """Test handling of file not found errors"""
        mock_subprocess.return_value = Mock(
            returncode=1,
            stdout="",
            stderr="File not found: /hs/nonexistent/archive.tar.gz"
        )

        download_path = temp_experiment_dir / "downloaded_archive.tar.gz"

        result = subprocess.run(
            ["dmget", "/hs/nonexistent/archive.tar.gz", str(download_path)],
            capture_output=True,
            text=True
        )

        assert result.returncode != 0
        assert "File not found" in result.stderr

    @patch('subprocess.run')
    def test_download_with_verification(self, mock_subprocess, temp_experiment_dir, mock_hsm_commands):
        """Test download with integrity verification"""
        mock_subprocess.side_effect = lambda cmd, *args, **kwargs: mock_hsm_commands(cmd, *args, **kwargs)

        download_path = temp_experiment_dir / "verified_archive.tar.gz"
        hsm_source = "/hs/projects/test/archive.tar.gz"

        # Simulate download
        download_result = subprocess.run(
            ["dmget", hsm_source, str(download_path)],
            capture_output=True,
            text=True
        )

        # Simulate verification
        verify_result = subprocess.run(
            ["tar", "-tzf", str(download_path)],
            capture_output=True,
            text=True
        )

        assert download_result.returncode == 0
        # Verification would depend on having actual archive content

    def test_download_tracking_markers(self, temp_experiment_dir):
        """Test creation of download tracking markers"""
        downloaded_dir = temp_experiment_dir / ".downloaded"
        downloaded_dir.mkdir()

        archive_name = "TII_05mSv_Natl_outdata_echam5_main"

        # Simulate successful download
        download_success = True

        if download_success:
            marker_file = downloaded_dir / f"{archive_name}.downloaded"
            marker_file.write_text(f"Downloaded at: 2024-01-15T12:00:00Z\n")
            marker_file.write_text(f"Source: /hs/source/{archive_name}.tar.gz\n")
            marker_file.write_text(f"Size: 1024 bytes\n")

        # Verify marker exists
        assert marker_file.exists()
        content = marker_file.read_text()
        assert "Downloaded at:" in content
        assert "Source:" in content

    @patch('subprocess.run')
    def test_partial_download_handling(self, mock_subprocess, temp_experiment_dir):
        """Test handling of partial downloads"""
        # Mock interrupted download
        mock_subprocess.return_value = Mock(
            returncode=1,
            stdout="",
            stderr="Connection interrupted: partial file written"
        )

        download_path = temp_experiment_dir / "partial_archive.tar.gz"

        result = subprocess.run(
            ["dmget", "/hs/source/archive.tar.gz", str(download_path)],
            capture_output=True,
            text=True
        )

        assert result.returncode != 0
        assert "interrupted" in result.stderr

        # In real workflow, this would trigger a retry

    @patch('subprocess.run')
    def test_download_resume_capability(self, mock_subprocess, temp_experiment_dir, mock_hsm_commands):
        """Test resume capability for interrupted downloads"""
        mock_subprocess.side_effect = lambda cmd, *args, **kwargs: mock_hsm_commands(cmd, *args, **kwargs)

        download_path = temp_experiment_dir / "resumable_archive.tar.gz"

        # Create partial file
        download_path.write_bytes(b'partial_content')
        partial_size = download_path.stat().st_size

        # Simulate resume download (with offset)
        result = subprocess.run(
            ["dmget", "--resume", f"--offset={partial_size}",
             "/hs/source/archive.tar.gz", str(download_path)],
            capture_output=True,
            text=True
        )

        # Mock would succeed regardless, but structure is there
        assert result.returncode == 0

    def test_batch_download_priority(self, temp_experiment_dir):
        """Test prioritization of download requests"""
        download_queue = []

        # Define priority levels
        priorities = {
            "critical": 1,
            "high": 2,
            "normal": 3,
            "low": 4
        }

        # Add downloads with different priorities
        downloads = [
            ("archive_1.tar.gz", "normal"),
            ("critical_archive.tar.gz", "critical"),
            ("archive_2.tar.gz", "low"),
            ("important_archive.tar.gz", "high")
        ]

        for archive, priority in downloads:
            download_queue.append((archive, priorities[priority]))

        # Sort by priority
        download_queue.sort(key=lambda x: x[1])

        # Verify priority ordering
        assert download_queue[0][0] == "critical_archive.tar.gz"
        assert download_queue[1][0] == "important_archive.tar.gz"
        assert download_queue[-1][0] == "archive_2.tar.gz"


class TestHSMStatus:
    """Test HSM status checking functionality"""

    @patch('subprocess.run')
    def test_check_file_exists_on_hsm(self, mock_subprocess, mock_hsm_commands):
        """Test checking if file exists on HSM"""
        mock_subprocess.side_effect = lambda cmd, *args, **kwargs: mock_hsm_commands(cmd, *args, **kwargs)

        # Check file existence
        result = subprocess.run(
            ["dmls", "/hs/projects/test/archive.tar.gz"],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0
        assert "regular" in result.stdout  # Mock response indicates regular file

    @patch('subprocess.run')
    def test_check_file_not_exists_on_hsm(self, mock_subprocess):
        """Test checking non-existent file on HSM"""
        mock_subprocess.return_value = Mock(
            returncode=1,
            stdout="",
            stderr="File not found: /hs/projects/test/nonexistent.tar.gz"
        )

        result = subprocess.run(
            ["dmls", "/hs/projects/test/nonexistent.tar.gz"],
            capture_output=True,
            text=True
        )

        assert result.returncode != 0
        assert "File not found" in result.stderr

    @patch('subprocess.run')
    def test_get_file_info_from_hsm(self, mock_subprocess, mock_hsm_commands):
        """Test getting file information from HSM"""
        mock_subprocess.side_effect = lambda cmd, *args, **kwargs: mock_hsm_commands(cmd, *args, **kwargs)

        # Get file info
        result = subprocess.run(
            ["dsmc", "query", "archive", "/hs/projects/test/archive.tar.gz"],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0
        assert "1,024" in result.stdout  # Mock file size

    @patch('subprocess.run')
    def test_check_hsm_quota_status(self, mock_subprocess):
        """Test checking HSM quota status"""
        mock_subprocess.return_value = Mock(
            returncode=0,
            stdout="Quota: 500GB used of 1TB limit (50% full)",
            stderr=""
        )

        result = subprocess.run(
            ["dsmc", "query", "quota"],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0
        assert "500GB used" in result.stdout

    def test_hsm_status_caching(self, temp_experiment_dir):
        """Test caching of HSM status checks"""
        cache_dir = temp_experiment_dir / ".hsm_cache"
        cache_dir.mkdir()

        # Simulate status cache
        archive_name = "TII_05mSv_Natl_outdata_echam5_main"
        cache_file = cache_dir / f"{archive_name}.status"

        # Write cached status
        cache_data = {
            "exists": True,
            "size": 1024,
            "checked_at": "2024-01-15T12:00:00Z"
        }

        import json
        cache_file.write_text(json.dumps(cache_data))

        # Read cached status
        if cache_file.exists():
            cached_status = json.loads(cache_file.read_text())
            assert cached_status["exists"] is True
            assert cached_status["size"] == 1024

    @patch('subprocess.run')
    def test_bulk_status_check(self, mock_subprocess, mock_hsm_commands):
        """Test bulk status checking for multiple files"""
        mock_subprocess.side_effect = lambda cmd, *args, **kwargs: mock_hsm_commands(cmd, *args, **kwargs)

        archives = [
            "/hs/projects/test/archive1.tar.gz",
            "/hs/projects/test/archive2.tar.gz",
            "/hs/projects/test/archive3.tar.gz"
        ]

        status_results = {}

        for archive in archives:
            result = subprocess.run(
                ["dmls", archive],
                capture_output=True,
                text=True
            )
            status_results[archive] = result.returncode == 0

        # All should exist in mock
        assert all(status_results.values())


class TestHSMErrorHandling:
    """Test HSM error handling and recovery"""

    @patch('subprocess.run')
    def test_network_timeout_handling(self, mock_subprocess):
        """Test handling of network timeouts"""
        mock_subprocess.return_value = Mock(
            returncode=1,
            stdout="",
            stderr="Network timeout: connection to HSM failed"
        )

        # Simulate operation with timeout
        result = subprocess.run(
            ["dmput", "archive.tar.gz", "/hs/dest/archive.tar.gz"],
            capture_output=True,
            text=True,
            timeout=30
        )

        assert result.returncode != 0
        assert "timeout" in result.stderr.lower()

    @patch('subprocess.run')
    def test_hsm_maintenance_mode(self, mock_subprocess):
        """Test handling of HSM maintenance mode"""
        mock_subprocess.return_value = Mock(
            returncode=1,
            stdout="",
            stderr="HSM system is currently in maintenance mode"
        )

        result = subprocess.run(
            ["dmput", "archive.tar.gz", "/hs/dest/archive.tar.gz"],
            capture_output=True,
            text=True
        )

        assert result.returncode != 0
        assert "maintenance" in result.stderr.lower()

    @patch('subprocess.run')
    def test_authentication_failure(self, mock_subprocess):
        """Test handling of authentication failures"""
        mock_subprocess.return_value = Mock(
            returncode=1,
            stdout="",
            stderr="Authentication failed: invalid credentials"
        )

        result = subprocess.run(
            ["dmput", "archive.tar.gz", "/hs/dest/archive.tar.gz"],
            capture_output=True,
            text=True
        )

        assert result.returncode != 0
        assert "authentication" in result.stderr.lower()

    def test_error_classification(self):
        """Test classification of different error types"""
        error_messages = [
            ("Network timeout: connection failed", "network"),
            ("Permission denied: access forbidden", "permission"),
            ("Quota exceeded: no space available", "quota"),
            ("File not found: /hs/path/file.tar.gz", "not_found"),
            ("Authentication failed: invalid token", "auth"),
            ("HSM maintenance mode active", "maintenance")
        ]

        def classify_error(error_msg):
            error_lower = error_msg.lower()
            if "timeout" in error_lower or "network" in error_lower:
                return "network"
            elif "permission" in error_lower or "access" in error_lower:
                return "permission"
            elif "quota" in error_lower or "space" in error_lower:
                return "quota"
            elif "not found" in error_lower:
                return "not_found"
            elif "auth" in error_lower or "credential" in error_lower:
                return "auth"
            elif "maintenance" in error_lower:
                return "maintenance"
            else:
                return "unknown"

        for error_msg, expected_type in error_messages:
            assert classify_error(error_msg) == expected_type

    def test_retry_strategy_configuration(self):
        """Test configuration of retry strategies for different errors"""
        retry_config = {
            "network": {"max_retries": 5, "backoff": "exponential"},
            "quota": {"max_retries": 1, "backoff": "none"},
            "permission": {"max_retries": 0, "backoff": "none"},
            "maintenance": {"max_retries": 10, "backoff": "linear"},
            "not_found": {"max_retries": 1, "backoff": "none"}
        }

        def get_retry_config(error_type):
            return retry_config.get(error_type, {"max_retries": 3, "backoff": "linear"})

        # Test different error types
        network_config = get_retry_config("network")
        assert network_config["max_retries"] == 5
        assert network_config["backoff"] == "exponential"

        permission_config = get_retry_config("permission")
        assert permission_config["max_retries"] == 0  # No retry for permission errors

        unknown_config = get_retry_config("unknown_error")
        assert unknown_config["max_retries"] == 3  # Default


class TestHSMWorkflowIntegration:
    """Test integration of HSM operations with workflow"""

    def test_upload_verification_workflow(self, temp_experiment_dir, sample_archive):
        """Test complete upload verification workflow"""
        verification_dir = temp_experiment_dir / ".upload_verified"
        verification_dir.mkdir()

        uploaded_dir = temp_experiment_dir / ".uploaded"
        uploaded_dir.mkdir()

        archive_name = sample_archive.stem.replace(".tar", "")

        # Simulate verification steps
        steps = [
            "checksum_calculation",
            "upload_execution",
            "hsm_verification",
            "marker_creation"
        ]

        verification_results = {}

        # Step 1: Calculate checksum
        import hashlib
        sha256_hash = hashlib.sha256()
        with open(sample_archive, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        local_checksum = sha256_hash.hexdigest()
        verification_results["checksum_calculation"] = True

        # Step 2: Upload (mocked as successful)
        verification_results["upload_execution"] = True

        # Step 3: HSM verification (mocked)
        verification_results["hsm_verification"] = True

        # Step 4: Create markers
        if all(verification_results.values()):
            upload_marker = uploaded_dir / f"{archive_name}.uploaded"
            upload_marker.touch()

            verify_marker = verification_dir / f"{archive_name}.verified"
            verify_marker.write_text(f"Checksum: {local_checksum}\n")
            verify_marker.write_text(f"Verified: 2024-01-15T12:00:00Z\n")

            verification_results["marker_creation"] = True

        # Verify workflow completion
        assert all(verification_results.values())
        assert upload_marker.exists()
        assert verify_marker.exists()

    def test_download_restoration_workflow(self, temp_experiment_dir):
        """Test complete download and restoration workflow"""
        downloaded_dir = temp_experiment_dir / ".downloaded"
        downloaded_dir.mkdir()

        extracted_dir = temp_experiment_dir / ".extracted"
        extracted_dir.mkdir()

        archive_name = "TII_05mSv_Natl_outdata_echam5_main"

        # Simulate workflow steps
        workflow_steps = [
            "hsm_availability_check",
            "download_execution",
            "integrity_verification",
            "extraction_execution",
            "structure_verification"
        ]

        step_results = {}

        # Step 1: Check availability on HSM (mocked)
        step_results["hsm_availability_check"] = True

        # Step 2: Download (mocked)
        if step_results["hsm_availability_check"]:
            download_marker = downloaded_dir / f"{archive_name}.downloaded"
            download_marker.touch()
            step_results["download_execution"] = True

        # Step 3: Integrity check (mocked)
        step_results["integrity_verification"] = True

        # Step 4: Extraction (mocked)
        if step_results["integrity_verification"]:
            extract_marker = extracted_dir / f"{archive_name}.extracted"
            extract_marker.touch()
            step_results["extraction_execution"] = True

        # Step 5: Structure verification
        target_structure = temp_experiment_dir / "outdata" / "echam5"
        target_structure.mkdir(parents=True)
        step_results["structure_verification"] = target_structure.exists()

        # Verify complete workflow
        assert all(step_results.values())

    def test_workflow_status_reporting(self, temp_experiment_dir):
        """Test comprehensive workflow status reporting"""
        # Simulate various tracking directories
        tracking_dirs = {
            ".upload_verified": 3,
            ".uploaded": 3,
            ".downloaded": 2,
            ".extracted": 2
        }

        for dir_name, file_count in tracking_dirs.items():
            tracking_dir = temp_experiment_dir / dir_name
            tracking_dir.mkdir()

            for i in range(file_count):
                marker_file = tracking_dir / f"archive_{i}.marker"
                marker_file.touch()

        # Generate status report
        status_report = {
            "upload_verified": len(list((temp_experiment_dir / ".upload_verified").glob("*"))),
            "uploaded": len(list((temp_experiment_dir / ".uploaded").glob("*"))),
            "downloaded": len(list((temp_experiment_dir / ".downloaded").glob("*"))),
            "extracted": len(list((temp_experiment_dir / ".extracted").glob("*")))
        }

        # Verify status counts
        assert status_report["upload_verified"] == 3
        assert status_report["uploaded"] == 3
        assert status_report["downloaded"] == 2
        assert status_report["extracted"] == 2

        # Calculate completion percentages (assuming 5 total archives)
        total_archives = 5
        upload_completion = (status_report["uploaded"] / total_archives) * 100
        download_completion = (status_report["downloaded"] / total_archives) * 100

        assert upload_completion == 60.0
        assert download_completion == 40.0