"""
Pytest configuration and fixtures for the "Generic Model" run fingerprint workflow tests
"""

import pytest
import tempfile
import shutil
import yaml
import os
import tarfile
from pathlib import Path
from unittest.mock import Mock, patch
from collections import defaultdict
from datetime import datetime

# Import the common functions being tested
import sys
sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))


@pytest.fixture
def temp_experiment_dir():
    """Create a temporary experiment directory structure for testing"""
    with tempfile.TemporaryDirectory() as tmpdir:
        exp_dir = Path(tmpdir) / "wottan-001"
        exp_dir.mkdir()

        # Create directory structure
        (exp_dir / "outdata" / "pegasus").mkdir(parents=True)
        (exp_dir / "outdata" / "poseidon").mkdir(parents=True)
        (exp_dir / "outdata" / "demeter").mkdir(parents=True)
        (exp_dir / "outdata" / "hermes").mkdir(parents=True)
        (exp_dir / "restart" / "pegasus").mkdir(parents=True)
        (exp_dir / "restart" / "poseidon").mkdir(parents=True)
        (exp_dir / "restart" / "demeter").mkdir(parents=True)
        (exp_dir / "restart" / "hermes").mkdir(parents=True)
        (exp_dir / "src" / "pegasus").mkdir(parents=True)
        (exp_dir / "src" / "poseidon").mkdir(parents=True)
        (exp_dir / "src" / "demeter").mkdir(parents=True)
        (exp_dir / "src" / "hermes").mkdir(parents=True)
        (exp_dir / "bin").mkdir()
        (exp_dir / "scripts").mkdir()
        (exp_dir / "log").mkdir()
        (exp_dir / "work").mkdir()
        (exp_dir / "input").mkdir()
        (exp_dir / "archive").mkdir()

        yield exp_dir


@pytest.fixture
def sample_config():
    """Sample configuration for testing"""
    return {
        "experiment": {
            "name": "wottan-001",
            "type": "gaiasim-generic-model"
        },
        "paths": {
            "root": "{experiment_root}",
            "archive": "archive/hsm.dmawi.de",
            "hsm_destination": "/hs/projects/p_tellus_users/simulations/pgierz/{experiment.type}/{experiment.name}"
        },
        "components": {
            "echam5": {
                "outdata": {
                    "path": "outdata/echam5",
                    "block_size": 100,
                    "date_pattern": "_(\\d{6})\\.(grb|nc)$",
                    "date_format": "%Y%m",
                    "file_patterns": {
                        "main_mm": ["TII_05mSv_Natl_echam5_main_mm_*.nc"],
                        "wiso_mm": ["TII_05mSv_Natl_echam5_wiso_mm_*.nc"]
                    },
                    "static_patterns": {
                        "auxiliary": ["codelist_*", "TII_05mSv_Natl_echam5_ATM_mm_*.grb"]
                    }
                },
                "restart": {
                    "path": "restart/echam5",
                    "block_size": 100,
                    "date_pattern": "_(\\d{8})\\.nc$",
                    "date_format": "%Y%m%d",
                    "file_patterns": {
                        "hdrestart": ["hdrestart_TII_05mSv_Natl_*.nc"]
                    }
                }
            },
            "mpiom": {
                "outdata": {
                    "path": "outdata/mpiom",
                    "block_size": 100,
                    "date_pattern": "_(\\d{8})_\\d{8}\\.(nc|grb)$",
                    "date_format": "%Y%m%d",
                    "file_patterns": {
                        "mpiom_main": ["TII_05mSv_Natl_mpiom_*.nc"]
                    }
                }
            }
        },
        "static": ["bin", "scripts", "log", "work", "input"]
    }


@pytest.fixture
def sample_files(temp_experiment_dir):
    """Create sample files in the experiment directory"""
    exp_dir = temp_experiment_dir

    # ECHAM5 files with proper naming convention
    echam5_files = [
        "TII_05mSv_Natl_echam5_main_mm_080001.nc",   # Year 800, Jan
        "TII_05mSv_Natl_echam5_main_mm_080012.nc",   # Year 800, Dec
        "TII_05mSv_Natl_echam5_main_mm_090001.nc",   # Year 900, Jan
        "TII_05mSv_Natl_echam5_wiso_mm_080001.nc",
        "TII_05mSv_Natl_echam5_wiso_mm_090001.nc",
        "codelist_echam5_main_mm",
        "TII_05mSv_Natl_echam5_ATM_mm_123112.grb"
    ]

    for filename in echam5_files:
        (exp_dir / "outdata" / "echam5" / filename).write_text(f"dummy content for {filename}")

    # MPIOM files
    mpiom_files = [
        "TII_05mSv_Natl_mpiom_08000101_08001231.nc",  # Year 800
        "TII_05mSv_Natl_mpiom_09000101_09001231.nc",  # Year 900
    ]

    for filename in mpiom_files:
        (exp_dir / "outdata" / "mpiom" / filename).write_text(f"dummy content for {filename}")

    # Restart files
    restart_files = [
        "hdrestart_TII_05mSv_Natl_08000101.nc",
        "hdrestart_TII_05mSv_Natl_09000101.nc",
    ]

    for filename in restart_files:
        (exp_dir / "restart" / "echam5" / filename).write_text(f"dummy content for {filename}")

    # Static files
    (exp_dir / "bin" / "echam5").write_text("echam5 executable")
    (exp_dir / "scripts" / "run.sh").write_text("#!/bin/bash\necho 'run script'")
    (exp_dir / "log" / "run.log").write_text("log content")

    return exp_dir


@pytest.fixture
def mock_config_with_root(sample_config, temp_experiment_dir):
    """Config with actual root path set"""
    config = sample_config.copy()
    config["paths"]["root"] = str(temp_experiment_dir)
    return config


@pytest.fixture
def mock_hsm_commands():
    """Mock HSM command responses"""
    responses = {
        "dmget": {"returncode": 0, "stdout": "", "stderr": ""},
        "dmls": {"returncode": 0, "stdout": "regular  /hs/path/file.tar.gz\n", "stderr": ""},
        "dmput": {"returncode": 0, "stdout": "", "stderr": ""},
        "dsmc": {"returncode": 0, "stdout": "Normal File--> 1,024 /hs/path/file.tar.gz\n", "stderr": ""}
    }

    def mock_subprocess_run(cmd, *args, **kwargs):
        """Mock subprocess.run for HSM commands"""
        result = Mock()

        if isinstance(cmd, list):
            command = cmd[0]
        else:
            command = cmd.split()[0]

        if command in responses:
            result.returncode = responses[command]["returncode"]
            result.stdout = responses[command]["stdout"]
            result.stderr = responses[command]["stderr"]
        else:
            # Default success for unknown commands
            result.returncode = 0
            result.stdout = ""
            result.stderr = ""

        return result

    return mock_subprocess_run


@pytest.fixture
def sample_archive(temp_experiment_dir):
    """Create a sample tar.gz archive for testing extraction"""
    archive_dir = temp_experiment_dir / "archive"
    archive_path = archive_dir / "TII_05mSv_Natl_outdata_echam5_auxiliary.tar.gz"

    # Create some files to archive
    temp_files_dir = temp_experiment_dir / "temp_archive_content"
    temp_files_dir.mkdir()

    files_to_archive = [
        "TII_05mSv_Natl_echam5_ATM_mm_105411.grb",
        "TII_05mSv_Natl_echam5_BOT_mm_123112.grb",
        "codelist_echam5_ATM_mm"
    ]

    for filename in files_to_archive:
        (temp_files_dir / filename).write_text(f"content of {filename}")

    # Create tar.gz archive
    with tarfile.open(archive_path, "w:gz") as tar:
        for file_path in temp_files_dir.iterdir():
            if file_path.is_file():
                tar.add(file_path, arcname=file_path.name)

    # Clean up temp files
    shutil.rmtree(temp_files_dir)

    return archive_path


@pytest.fixture
def mock_snakemake_context():
    """Mock Snakemake context variables"""
    mock_config = {
        "experiment": {"name": "TII_05mSv_Natl", "type": "cosmos-aso-wiso-hosing"},
        "paths": {"root": "/tmp/test_experiment", "archive": "archive/hsm.dmawi.de"},
        "components": {},
        "static": ["bin", "scripts", "log"]
    }

    # Mock global variables that would be set by Snakemake
    context = {
        "config": mock_config,
        "EXPERIMENT": "TII_05mSv_Natl",
        "ROOT_PATH": Path("/tmp/test_experiment"),
        "ARCHIVE_PATH": Path("/tmp/test_experiment/archive/hsm.dmawi.de"),
        "HSM_DEST": "/hs/projects/test/TII_05mSv_Natl"
    }

    return context


@pytest.fixture
def malformed_files(temp_experiment_dir):
    """Create malformed files for edge case testing"""
    exp_dir = temp_experiment_dir

    # Files with incorrect naming patterns
    malformed_files = [
        "wrong_format_file.nc",                    # No experiment prefix
        "TII_05mSv_Natl_echam5_no_date.grb",      # Missing date
        "TII_05mSv_Natl_echam5_bad_date_999999.nc", # Invalid date
        "TII_05mSv_Natl_echam5_.nc",              # Empty pattern
        "TII_05mSv_Natl_echam5_main_mm_abc123.nc" # Non-numeric date
    ]

    for filename in malformed_files:
        (exp_dir / "outdata" / "echam5" / filename).write_text(f"malformed: {filename}")

    # Empty directories
    (exp_dir / "outdata" / "empty_component").mkdir()

    # Binary files (to test size calculations)
    binary_file = exp_dir / "outdata" / "echam5" / "large_binary.nc"
    binary_file.write_bytes(b'\x00' * 1024 * 1024)  # 1MB file

    return exp_dir


@pytest.fixture
def archive_metadata_samples():
    """Sample archive metadata for catalog tests"""
    return {
        "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899": {
            "component": "echam5",
            "filetype": "outdata",
            "pattern": "main_mm",
            "year_range": "0800-0899",
            "variables": ["temp", "precip", "pressure"],
            "file_count": 1200,
            "size_bytes": 5368709120,  # 5GB
            "checksum": "sha256:abcd1234...",
            "created": "2024-01-15T10:30:00Z"
        },
        "TII_05mSv_Natl_restart_mpiom_restart_year_0800-0899": {
            "component": "mpiom",
            "filetype": "restart",
            "pattern": "restart",
            "year_range": "0800-0899",
            "variables": ["u", "v", "temp", "salt"],
            "file_count": 100,
            "size_bytes": 1073741824,  # 1GB
            "checksum": "sha256:efgh5678...",
            "created": "2024-01-15T11:00:00Z"
        }
    }


@pytest.fixture(autouse=True)
def mock_environment():
    """Mock environment variables and system context"""
    with patch.dict(os.environ, {
        'USER': 'testuser',
        'HOME': '/home/testuser',
        'TMPDIR': '/tmp'
    }):
        yield


@pytest.fixture
def corrupted_archive(temp_experiment_dir):
    """Create a corrupted archive for error testing"""
    archive_dir = temp_experiment_dir / "archive"
    corrupted_path = archive_dir / "corrupted_archive.tar.gz"

    # Write invalid tar.gz content
    corrupted_path.write_bytes(b'this is not a valid tar.gz file')

    return corrupted_path


class MockDateTime:
    """Mock datetime for reproducible testing"""

    @staticmethod
    def now():
        return datetime(2024, 1, 15, 12, 0, 0)

    @staticmethod
    def isoformat():
        return "2024-01-15T12:00:00"


@pytest.fixture
def mock_datetime():
    """Mock datetime.datetime.now() for consistent test results"""
    with patch('datetime.datetime', MockDateTime):
        yield MockDateTime
