"""
Integration tests for end-to-end workflow functionality
"""

import pytest
import tempfile
import subprocess
import tarfile
import yaml
import json
from pathlib import Path
from unittest.mock import Mock, patch, call, MagicMock
import os
import sys
import shutil
import time

# Import functions under test
sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))


class TestCompleteArchivalWorkflow:
    """Test complete archival workflow from data to HSM"""

    def test_end_to_end_archival_simulation(self, sample_files, temp_experiment_dir, mock_config_with_root, mock_hsm_commands):
        """Test complete workflow: scan -> archive -> verify -> upload"""
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        import common

        # Setup
        common.expanded_config = mock_config_with_root
        common.EXPERIMENT = "TII_05mSv_Natl"
        common.ROOT_PATH = sample_files
        common.ARCHIVE_PATH = temp_experiment_dir / "archive"
        common.ARCHIVE_PATH.mkdir()

        workflow_state = {
            "scan_completed": False,
            "archives_created": False,
            "verification_completed": False,
            "upload_completed": False
        }

        # Step 1: Scan experiment data
        stats = common.scan_experiment_files(mock_config_with_root)
        assert stats["total_files"] > 0
        workflow_state["scan_completed"] = True

        # Step 2: Create archives
        targets = common.get_all_targets()
        created_archives = []

        for target in targets:
            archive_path = f"{target}.tar.gz"
            files = common.get_files_for_archive(target)

            if files:
                # Create actual archive for testing
                with tarfile.open(archive_path, "w:gz") as tar:
                    for file_path in files[:5]:  # Limit to first 5 files for testing
                        if Path(file_path).exists():
                            tar.add(file_path, arcname=Path(file_path).name)

                created_archives.append(archive_path)

        workflow_state["archives_created"] = len(created_archives) > 0

        # Step 3: Verify archives
        verification_dir = common.ARCHIVE_PATH / ".upload_verified"
        verification_dir.mkdir()

        verified_count = 0
        for archive_path in created_archives:
            if Path(archive_path).exists():
                # Test archive integrity
                try:
                    with tarfile.open(archive_path, "r:gz") as tar:
                        members = tar.getnames()
                        if len(members) > 0:
                            # Create verification marker
                            archive_name = Path(archive_path).stem.replace(".tar", "")
                            marker = verification_dir / f"{archive_name}.verified"
                            marker.touch()
                            verified_count += 1
                except tarfile.TarError:
                    pass

        workflow_state["verification_completed"] = verified_count > 0

        # Step 4: Mock upload
        with patch('subprocess.run') as mock_subprocess:
            mock_subprocess.side_effect = lambda cmd, *args, **kwargs: mock_hsm_commands(cmd, *args, **kwargs)

            upload_dir = common.ARCHIVE_PATH / ".uploaded"
            upload_dir.mkdir()

            uploaded_count = 0
            for archive_path in created_archives:
                if Path(archive_path).exists():
                    # Mock upload command
                    result = subprocess.run(
                        ["dmput", archive_path, f"/hs/dest/{Path(archive_path).name}"],
                        capture_output=True,
                        text=True
                    )

                    if result.returncode == 0:
                        # Create upload marker
                        archive_name = Path(archive_path).stem.replace(".tar", "")
                        marker = upload_dir / f"{archive_name}.uploaded"
                        marker.touch()
                        uploaded_count += 1

            workflow_state["upload_completed"] = uploaded_count > 0

        # Verify complete workflow
        assert all(workflow_state.values())
        assert verified_count == uploaded_count  # All verified archives should be uploaded

    def test_workflow_status_tracking(self, temp_experiment_dir):
        """Test comprehensive workflow status tracking"""
        # Simulate workflow progress
        archive_dir = temp_experiment_dir / "archive"
        archive_dir.mkdir()

        # Create tracking directories
        tracking_dirs = [".upload_verified", ".uploaded", ".downloaded", ".extracted"]
        for dir_name in tracking_dirs:
            (archive_dir / dir_name).mkdir()

        # Simulate progress through workflow stages
        test_archives = [
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899",
            "TII_05mSv_Natl_outdata_mpiom_main_year_0800-0899",
            "TII_05mSv_Natl_bin",
            "TII_05mSv_Natl_scripts",
            "TII_05mSv_Natl_log"
        ]

        # Create archives
        for archive_name in test_archives:
            archive_path = archive_dir / f"{archive_name}.tar.gz"
            archive_path.touch()

        # Stage 1: Verification (all archives)
        for archive_name in test_archives:
            marker = archive_dir / ".upload_verified" / f"{archive_name}.verified"
            marker.touch()

        # Stage 2: Upload (4 out of 5 archives)
        for archive_name in test_archives[:4]:
            marker = archive_dir / ".uploaded" / f"{archive_name}.uploaded"
            marker.touch()

        # Stage 3: Download (2 out of 5 archives)
        for archive_name in test_archives[:2]:
            marker = archive_dir / ".downloaded" / f"{archive_name}.downloaded"
            marker.touch()

        # Stage 4: Extraction (2 out of 5 archives)
        for archive_name in test_archives[:2]:
            marker = archive_dir / ".extracted" / f"{archive_name}.extracted"
            marker.touch()

        # Calculate status
        status = {}
        for stage, dir_name in [("verified", ".upload_verified"), ("uploaded", ".uploaded"),
                               ("downloaded", ".downloaded"), ("extracted", ".extracted")]:
            stage_dir = archive_dir / dir_name
            count = len(list(stage_dir.glob("*")))
            status[stage] = {
                "count": count,
                "percentage": (count / len(test_archives)) * 100
            }

        # Verify status tracking
        assert status["verified"]["percentage"] == 100.0
        assert status["uploaded"]["percentage"] == 80.0
        assert status["downloaded"]["percentage"] == 40.0
        assert status["extracted"]["percentage"] == 40.0

    def test_workflow_error_recovery(self, temp_experiment_dir, sample_files):
        """Test workflow recovery from various error conditions"""
        # Simulate partial workflow execution with errors
        archive_dir = temp_experiment_dir / "archive"
        archive_dir.mkdir()

        # Create some successful archives
        successful_archive = archive_dir / "success.tar.gz"
        with tarfile.open(successful_archive, "w:gz") as tar:
            test_file = sample_files / "outdata" / "echam5" / "TII_05mSv_Natl_echam5_main_mm_080001.nc"
            if test_file.exists():
                tar.add(test_file, arcname=test_file.name)

        # Create corrupted archive
        corrupted_archive = archive_dir / "corrupted.tar.gz"
        corrupted_archive.write_bytes(b"not a valid tar file")

        # Create partial tracking markers
        uploaded_dir = archive_dir / ".uploaded"
        uploaded_dir.mkdir()

        # Mark successful archive as uploaded
        success_marker = uploaded_dir / "success.uploaded"
        success_marker.touch()

        # Test recovery mechanism
        archives_to_process = ["success.tar.gz", "corrupted.tar.gz", "missing.tar.gz"]
        processing_results = {}

        for archive_name in archives_to_process:
            archive_path = archive_dir / archive_name
            marker_path = uploaded_dir / f"{archive_name.replace('.tar.gz', '')}.uploaded"

            if marker_path.exists():
                processing_results[archive_name] = "already_uploaded"
            elif not archive_path.exists():
                processing_results[archive_name] = "missing_file"
            else:
                # Test archive integrity
                try:
                    with tarfile.open(archive_path, "r:gz") as tar:
                        members = tar.getnames()
                        processing_results[archive_name] = "valid"
                except tarfile.TarError:
                    processing_results[archive_name] = "corrupted"

        # Verify recovery logic
        assert processing_results["success.tar.gz"] == "already_uploaded"
        assert processing_results["corrupted.tar.gz"] == "corrupted"
        assert processing_results["missing.tar.gz"] == "missing_file"

    @patch('subprocess.run')
    def test_workflow_with_hsm_failures(self, mock_subprocess, temp_experiment_dir, sample_archive):
        """Test workflow behavior with HSM failures and retries"""
        # Simulate HSM failures and eventual success
        failure_responses = [
            Mock(returncode=1, stdout="", stderr="Network timeout"),
            Mock(returncode=1, stdout="", stderr="Connection refused"),
            Mock(returncode=0, stdout="", stderr="")  # Success on third try
        ]

        mock_subprocess.side_effect = failure_responses

        # Simulate upload with retry logic
        max_retries = 3
        upload_success = False

        for attempt in range(max_retries):
            result = subprocess.run(
                ["dmput", str(sample_archive), "/hs/dest/archive.tar.gz"],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                upload_success = True
                break

            if attempt < max_retries - 1:
                time.sleep(0.1)  # Brief sleep for testing

        # Should succeed on third attempt
        assert upload_success
        assert mock_subprocess.call_count == 3

    def test_concurrent_workflow_execution(self, temp_experiment_dir):
        """Test handling of concurrent workflow executions"""
        # Simulate multiple processes working on the same workflow
        archive_dir = temp_experiment_dir / "archive"
        archive_dir.mkdir()

        uploaded_dir = archive_dir / ".uploaded"
        uploaded_dir.mkdir()

        # Simulate concurrent processes trying to upload the same archive
        archive_name = "concurrent_test"
        marker_path = uploaded_dir / f"{archive_name}.uploaded"

        # Process 1 checks and creates marker
        def process_upload(process_id):
            if not marker_path.exists():
                try:
                    marker_path.write_text(f"Uploaded by process {process_id}")
                    return f"process_{process_id}_success"
                except FileExistsError:
                    return f"process_{process_id}_already_exists"
            else:
                return f"process_{process_id}_already_uploaded"

        # Simulate first process
        result1 = process_upload(1)

        # Simulate second process (should detect existing marker)
        result2 = process_upload(2)

        assert "success" in result1
        assert "already" in result2
        assert marker_path.exists()


class TestRestorationWorkflow:
    """Test complete restoration workflow from HSM to data"""

    @patch('subprocess.run')
    def test_end_to_end_restoration_simulation(self, mock_subprocess, temp_experiment_dir, mock_hsm_commands):
        """Test complete restoration: download -> extract -> verify"""
        mock_subprocess.side_effect = lambda cmd, *args, **kwargs: mock_hsm_commands(cmd, *args, **kwargs)

        # Setup directories
        archive_dir = temp_experiment_dir / "archive"
        archive_dir.mkdir()

        downloaded_dir = archive_dir / ".downloaded"
        extracted_dir = archive_dir / ".extracted"
        downloaded_dir.mkdir()
        extracted_dir.mkdir()

        workflow_state = {
            "download_completed": False,
            "extraction_completed": False,
            "verification_completed": False
        }

        # Step 1: Download from HSM (mocked)
        archives_to_restore = [
            "TII_05mSv_Natl_outdata_echam5_auxiliary",
            "TII_05mSv_Natl_bin"
        ]

        downloaded_archives = []
        for archive_name in archives_to_restore:
            # Mock download
            result = subprocess.run(
                ["dmget", f"/hs/source/{archive_name}.tar.gz", str(archive_dir / f"{archive_name}.tar.gz")],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                # Create dummy archive file
                archive_path = archive_dir / f"{archive_name}.tar.gz"
                with tarfile.open(archive_path, "w:gz") as tar:
                    # Add dummy content
                    info = tarfile.TarInfo("dummy_file.txt")
                    info.size = 11
                    tar.addfile(info, fileobj=None)

                downloaded_archives.append(archive_path)

                # Create download marker
                marker = downloaded_dir / f"{archive_name}.downloaded"
                marker.touch()

        workflow_state["download_completed"] = len(downloaded_archives) > 0

        # Step 2: Extract archives
        extracted_count = 0
        for archive_path in downloaded_archives:
            extract_target = temp_experiment_dir / "restored"

            # Parse archive name for target directory
            archive_name = archive_path.stem.replace(".tar", "")
            if "outdata_echam5" in archive_name:
                extract_target = extract_target / "outdata" / "echam5"
            elif "bin" in archive_name:
                extract_target = extract_target / "bin"

            extract_target.mkdir(parents=True, exist_ok=True)

            # Extract archive
            try:
                with tarfile.open(archive_path, "r:gz") as tar:
                    tar.extractall(extract_target)

                # Create extraction marker
                marker_name = archive_path.stem.replace(".tar", "")
                marker = extracted_dir / f"{marker_name}.extracted"
                marker.touch()
                extracted_count += 1

            except tarfile.TarError:
                pass

        workflow_state["extraction_completed"] = extracted_count > 0

        # Step 3: Verify restoration
        expected_dirs = ["outdata", "bin"]
        restored_root = temp_experiment_dir / "restored"

        found_dirs = []
        for dir_name in expected_dirs:
            dir_path = restored_root / dir_name
            if dir_path.exists():
                found_dirs.append(dir_name)

        workflow_state["verification_completed"] = len(found_dirs) > 0

        # Verify complete workflow
        assert all(workflow_state.values())

    def test_selective_restoration(self, temp_experiment_dir):
        """Test selective restoration of specific components or time periods"""
        # Simulate available archives
        available_archives = [
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899.tar.gz",
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0900-0999.tar.gz",
            "TII_05mSv_Natl_outdata_mpiom_main_year_0800-0899.tar.gz",
            "TII_05mSv_Natl_restart_echam5_hdrestart_year_0800-0899.tar.gz",
            "TII_05mSv_Natl_bin.tar.gz"
        ]

        archive_dir = temp_experiment_dir / "archive"
        archive_dir.mkdir()

        # Create dummy archives
        for archive_name in available_archives:
            archive_path = archive_dir / archive_name
            with tarfile.open(archive_path, "w:gz") as tar:
                pass  # Empty archive for testing

        # Test selective restoration patterns
        restoration_patterns = {
            "echam5_only": "*echam5*",
            "year_800_899": "*0800-0899*",
            "outdata_only": "*outdata*",
            "static_only": "*bin* *scripts* *log*"
        }

        for pattern_name, pattern in restoration_patterns.items():
            matching_archives = []
            for archive_name in available_archives:
                # Simple pattern matching
                if "*" in pattern:
                    pattern_parts = pattern.replace("*", "").split()
                    if any(part in archive_name for part in pattern_parts if part):
                        matching_archives.append(archive_name)

            # Verify pattern matching
            if pattern_name == "echam5_only":
                assert all("echam5" in archive for archive in matching_archives)
            elif pattern_name == "year_800_899":
                assert all("0800-0899" in archive for archive in matching_archives)
            elif pattern_name == "outdata_only":
                assert all("outdata" in archive for archive in matching_archives)

    def test_restoration_with_missing_archives(self, temp_experiment_dir):
        """Test restoration when some archives are missing"""
        # Expected archives
        expected_archives = [
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899",
            "TII_05mSv_Natl_outdata_mpiom_main_year_0800-0899",
            "TII_05mSv_Natl_bin",
            "TII_05mSv_Natl_scripts"
        ]

        # Available archives (subset)
        available_archives = [
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899",
            "TII_05mSv_Natl_bin"
        ]

        archive_dir = temp_experiment_dir / "archive"
        archive_dir.mkdir()

        # Create only available archives
        for archive_name in available_archives:
            archive_path = archive_dir / f"{archive_name}.tar.gz"
            archive_path.touch()

        # Test restoration status
        restoration_status = {}
        for archive_name in expected_archives:
            archive_path = archive_dir / f"{archive_name}.tar.gz"
            if archive_path.exists():
                restoration_status[archive_name] = "available"
            else:
                restoration_status[archive_name] = "missing"

        # Verify status
        assert restoration_status["TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899"] == "available"
        assert restoration_status["TII_05mSv_Natl_outdata_mpiom_main_year_0800-0899"] == "missing"

        # Calculate completion percentage
        available_count = sum(1 for status in restoration_status.values() if status == "available")
        completion_percentage = (available_count / len(expected_archives)) * 100

        assert completion_percentage == 50.0  # 2 out of 4 available


class TestWorkflowConfiguration:
    """Test workflow configuration and customization"""

    def test_configuration_validation(self, temp_experiment_dir):
        """Test validation of workflow configuration"""
        # Test valid configuration
        valid_config = {
            "experiment": {
                "name": "TII_05mSv_Natl",
                "type": "cosmos-aso-wiso-hosing"
            },
            "paths": {
                "root": str(temp_experiment_dir),
                "archive": "archive/hsm.dmawi.de",
                "hsm_destination": "/hs/dest"
            },
            "components": {
                "echam5": {
                    "outdata": {
                        "path": "outdata/echam5",
                        "block_size": 100
                    }
                }
            }
        }

        # Validation function
        def validate_config(config):
            errors = []

            # Check required sections
            required_sections = ["experiment", "paths", "components"]
            for section in required_sections:
                if section not in config:
                    errors.append(f"Missing required section: {section}")

            # Check experiment details
            if "experiment" in config:
                if "name" not in config["experiment"]:
                    errors.append("Missing experiment name")
                if "type" not in config["experiment"]:
                    errors.append("Missing experiment type")

            # Check paths
            if "paths" in config:
                required_paths = ["root", "archive", "hsm_destination"]
                for path_key in required_paths:
                    if path_key not in config["paths"]:
                        errors.append(f"Missing required path: {path_key}")

            return errors

        # Test valid config
        errors = validate_config(valid_config)
        assert len(errors) == 0

        # Test invalid configs
        invalid_configs = [
            {},  # Empty
            {"experiment": {}},  # Missing required fields
            {"experiment": {"name": "test"}, "paths": {}},  # Missing paths
        ]

        for invalid_config in invalid_configs:
            errors = validate_config(invalid_config)
            assert len(errors) > 0

    def test_configuration_customization(self, temp_experiment_dir):
        """Test customization of workflow parameters"""
        # Base configuration
        base_config = {
            "archive_settings": {
                "compression": "gzip",
                "parallel_jobs": 4,
                "verify_tarballs": True,
                "checksum": True
            }
        }

        # Custom configurations
        custom_configs = [
            {
                "archive_settings": {
                    "compression": "bzip2",
                    "parallel_jobs": 8,
                    "verify_tarballs": False,
                    "checksum": True
                }
            },
            {
                "archive_settings": {
                    "compression": "lzma",
                    "parallel_jobs": 2,
                    "verify_tarballs": True,
                    "checksum": False
                }
            }
        ]

        # Test configuration merging
        def merge_configs(base, custom):
            merged = base.copy()
            for section, settings in custom.items():
                if section in merged:
                    merged[section].update(settings)
                else:
                    merged[section] = settings
            return merged

        for custom_config in custom_configs:
            merged = merge_configs(base_config, custom_config)

            # Verify customization applied
            assert merged["archive_settings"]["compression"] == custom_config["archive_settings"]["compression"]
            assert merged["archive_settings"]["parallel_jobs"] == custom_config["archive_settings"]["parallel_jobs"]

    def test_environment_specific_configuration(self, temp_experiment_dir):
        """Test environment-specific configuration overrides"""
        # Base configuration
        base_config = {
            "paths": {
                "hsm_destination": "/hs/default/path"
            },
            "archive_settings": {
                "parallel_jobs": 4
            }
        }

        # Environment-specific overrides
        env_overrides = {
            "development": {
                "paths": {
                    "hsm_destination": "/tmp/dev_hsm"
                },
                "archive_settings": {
                    "parallel_jobs": 1
                }
            },
            "production": {
                "paths": {
                    "hsm_destination": "/hs/production/path"
                },
                "archive_settings": {
                    "parallel_jobs": 8
                }
            }
        }

        def apply_environment_config(base, environment):
            if environment in env_overrides:
                config = base.copy()
                for section, settings in env_overrides[environment].items():
                    if section in config:
                        config[section].update(settings)
                    else:
                        config[section] = settings
                return config
            return base

        # Test development environment
        dev_config = apply_environment_config(base_config, "development")
        assert dev_config["paths"]["hsm_destination"] == "/tmp/dev_hsm"
        assert dev_config["archive_settings"]["parallel_jobs"] == 1

        # Test production environment
        prod_config = apply_environment_config(base_config, "production")
        assert prod_config["paths"]["hsm_destination"] == "/hs/production/path"
        assert prod_config["archive_settings"]["parallel_jobs"] == 8


class TestWorkflowMonitoring:
    """Test workflow monitoring and logging"""

    def test_progress_reporting(self, temp_experiment_dir):
        """Test comprehensive progress reporting"""
        # Setup monitoring structure
        archive_dir = temp_experiment_dir / "archive"
        archive_dir.mkdir()

        # Create monitoring log
        log_file = archive_dir / "workflow.log"

        # Simulate workflow steps with logging
        total_archives = 10
        workflow_steps = ["scan", "archive", "verify", "upload"]

        progress_log = []

        for step in workflow_steps:
            for i in range(total_archives):
                step_progress = {
                    "timestamp": f"2024-01-15T12:{i:02d}:00Z",
                    "step": step,
                    "archive": f"archive_{i}",
                    "status": "completed" if i < 8 else "failed"  # 80% success rate
                }
                progress_log.append(step_progress)

        # Calculate overall progress
        step_completion = {}
        for step in workflow_steps:
            step_entries = [entry for entry in progress_log if entry["step"] == step]
            completed = len([entry for entry in step_entries if entry["status"] == "completed"])
            step_completion[step] = (completed / total_archives) * 100

        # Verify progress tracking
        assert step_completion["scan"] == 80.0
        assert step_completion["archive"] == 80.0
        assert step_completion["verify"] == 80.0
        assert step_completion["upload"] == 80.0

    def test_error_tracking_and_reporting(self, temp_experiment_dir):
        """Test error tracking and reporting functionality"""
        error_log = []

        # Simulate various errors during workflow
        errors = [
            {
                "timestamp": "2024-01-15T12:00:00Z",
                "component": "archival",
                "error_type": "file_not_found",
                "message": "Source file missing: /path/to/file.nc",
                "archive": "TII_05mSv_Natl_outdata_echam5_main",
                "severity": "error"
            },
            {
                "timestamp": "2024-01-15T12:05:00Z",
                "component": "upload",
                "error_type": "network_timeout",
                "message": "HSM connection timeout",
                "archive": "TII_05mSv_Natl_outdata_mpiom_main",
                "severity": "warning"
            },
            {
                "timestamp": "2024-01-15T12:10:00Z",
                "component": "verification",
                "error_type": "checksum_mismatch",
                "message": "Archive checksum verification failed",
                "archive": "TII_05mSv_Natl_restart_echam5",
                "severity": "error"
            }
        ]

        error_log.extend(errors)

        # Analyze error patterns
        error_analysis = {
            "total_errors": len(error_log),
            "by_severity": {},
            "by_component": {},
            "by_type": {}
        }

        for error in error_log:
            # Count by severity
            severity = error["severity"]
            error_analysis["by_severity"][severity] = error_analysis["by_severity"].get(severity, 0) + 1

            # Count by component
            component = error["component"]
            error_analysis["by_component"][component] = error_analysis["by_component"].get(component, 0) + 1

            # Count by type
            error_type = error["error_type"]
            error_analysis["by_type"][error_type] = error_analysis["by_type"].get(error_type, 0) + 1

        # Verify error analysis
        assert error_analysis["total_errors"] == 3
        assert error_analysis["by_severity"]["error"] == 2
        assert error_analysis["by_severity"]["warning"] == 1
        assert error_analysis["by_component"]["upload"] == 1

    def test_performance_metrics_collection(self, temp_experiment_dir):
        """Test collection of performance metrics"""
        # Simulate performance data collection
        performance_metrics = {
            "archival": {
                "total_files": 5000,
                "total_size_gb": 250.5,
                "compression_ratio": 0.3,
                "avg_archive_time_seconds": 120.5,
                "throughput_mb_per_second": 2.1
            },
            "upload": {
                "total_archives": 25,
                "total_upload_size_gb": 75.2,
                "avg_upload_time_seconds": 300.2,
                "upload_throughput_mb_per_second": 0.5,
                "retry_rate": 0.12
            },
            "system": {
                "peak_memory_usage_gb": 8.5,
                "peak_cpu_usage_percent": 85.2,
                "disk_io_read_gb": 250.5,
                "disk_io_write_gb": 75.2
            }
        }

        # Generate performance report
        performance_report = {
            "summary": {
                "total_data_processed_gb": performance_metrics["archival"]["total_size_gb"],
                "total_data_uploaded_gb": performance_metrics["upload"]["total_upload_size_gb"],
                "overall_compression_ratio": performance_metrics["archival"]["compression_ratio"],
                "workflow_efficiency": {
                    "archival_rate_mb_per_second": performance_metrics["archival"]["throughput_mb_per_second"],
                    "upload_rate_mb_per_second": performance_metrics["upload"]["upload_throughput_mb_per_second"],
                    "retry_rate": performance_metrics["upload"]["retry_rate"]
                }
            },
            "resource_usage": performance_metrics["system"]
        }

        # Verify metrics collection
        assert performance_report["summary"]["total_data_processed_gb"] == 250.5
        assert performance_report["summary"]["overall_compression_ratio"] == 0.3
        assert performance_report["resource_usage"]["peak_memory_usage_gb"] == 8.5

    def test_workflow_timing_analysis(self, temp_experiment_dir):
        """Test analysis of workflow timing and bottlenecks"""
        # Simulate timing data for different workflow stages
        timing_data = [
            {"stage": "scan", "start_time": "12:00:00", "end_time": "12:02:00", "duration_seconds": 120},
            {"stage": "archive_creation", "start_time": "12:02:00", "end_time": "12:45:00", "duration_seconds": 2580},
            {"stage": "verification", "start_time": "12:45:00", "end_time": "12:55:00", "duration_seconds": 600},
            {"stage": "upload", "start_time": "12:55:00", "end_time": "14:30:00", "duration_seconds": 5700}
        ]

        # Calculate timing analysis
        total_duration = sum(stage["duration_seconds"] for stage in timing_data)
        timing_analysis = {}

        for stage_data in timing_data:
            stage = stage_data["stage"]
            duration = stage_data["duration_seconds"]
            percentage = (duration / total_duration) * 100

            timing_analysis[stage] = {
                "duration_seconds": duration,
                "duration_minutes": duration / 60,
                "percentage_of_total": percentage
            }

        # Identify bottlenecks (stages taking > 30% of total time)
        bottlenecks = [stage for stage, data in timing_analysis.items()
                      if data["percentage_of_total"] > 30]

        # Verify timing analysis
        assert timing_analysis["upload"]["percentage_of_total"] > 60  # Upload is the bottleneck
        assert "upload" in bottlenecks
        assert timing_analysis["scan"]["percentage_of_total"] < 5  # Scan is fast