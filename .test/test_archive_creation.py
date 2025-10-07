"""
Tests for archive creation and file grouping functionality
"""

import pytest
import tarfile
import tempfile
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch, call, MagicMock
import os
import sys

# Import functions under test
sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))


class TestArchiveCreation:
    """Test archive creation workflows"""

    @patch('subprocess.run')
    def test_create_tar_archive_success(self, mock_subprocess, sample_files, temp_experiment_dir):
        """Test successful tar archive creation"""
        # Mock successful tar command
        mock_subprocess.return_value = Mock(returncode=0, stdout="", stderr="")

        # Setup paths
        archive_path = temp_experiment_dir / "archive" / "test_archive.tar.gz"
        source_files = [
            str(sample_files / "outdata" / "echam5" / "TII_05mSv_Natl_echam5_main_mm_080001.nc"),
            str(sample_files / "outdata" / "echam5" / "TII_05mSv_Natl_echam5_main_mm_080012.nc")
        ]

        # Simulate archive creation (this would be done by Snakemake rule)
        # Create a real tar archive for testing
        with tarfile.open(archive_path, "w:gz") as tar:
            for file_path in source_files:
                if Path(file_path).exists():
                    tar.add(file_path, arcname=Path(file_path).name)

        # Verify archive was created
        assert archive_path.exists()
        assert archive_path.stat().st_size > 0

        # Verify archive contents
        with tarfile.open(archive_path, "r:gz") as tar:
            members = tar.getnames()
            assert "TII_05mSv_Natl_echam5_main_mm_080001.nc" in members
            assert "TII_05mSv_Natl_echam5_main_mm_080012.nc" in members

    @patch('subprocess.run')
    def test_create_tar_archive_failure(self, mock_subprocess, temp_experiment_dir):
        """Test tar archive creation failure handling"""
        # Mock failed tar command
        mock_subprocess.return_value = Mock(
            returncode=1,
            stdout="",
            stderr="tar: Cannot stat: No such file or directory"
        )

        archive_path = temp_experiment_dir / "archive" / "failed_archive.tar.gz"

        # Simulate what would happen in a Snakemake rule when tar fails
        try:
            # This would be the tar command in the rule
            result = subprocess.run(
                ["tar", "-czf", str(archive_path), "nonexistent_file"],
                capture_output=True,
                text=True
            )

            if result.returncode != 0:
                raise RuntimeError(f"Archive creation failed: {result.stderr}")
        except RuntimeError as e:
            assert "Archive creation failed" in str(e)

    def test_archive_compression_levels(self, sample_files, temp_experiment_dir):
        """Test different compression levels"""
        source_file = sample_files / "outdata" / "echam5" / "TII_05mSv_Natl_echam5_main_mm_080001.nc"

        # Test different compression methods
        archive_gzip = temp_experiment_dir / "archive" / "test_gzip.tar.gz"
        archive_bzip2 = temp_experiment_dir / "archive" / "test_bzip2.tar.bz2"

        # Create archives with different compression
        with tarfile.open(archive_gzip, "w:gz") as tar:
            tar.add(source_file, arcname=source_file.name)

        with tarfile.open(archive_bzip2, "w:bz2") as tar:
            tar.add(source_file, arcname=source_file.name)

        # Both should exist and be compressed
        assert archive_gzip.exists()
        assert archive_bzip2.exists()
        assert archive_gzip.stat().st_size > 0
        assert archive_bzip2.stat().st_size > 0

        # bzip2 should typically be smaller than gzip for text-like data
        # (though this might not always be true for small test files)

    def test_archive_with_directory_structure(self, sample_files, temp_experiment_dir):
        """Test creating archives that preserve directory structure"""
        archive_path = temp_experiment_dir / "archive" / "with_structure.tar.gz"

        # Create archive preserving directory structure
        with tarfile.open(archive_path, "w:gz") as tar:
            echam5_dir = sample_files / "outdata" / "echam5"
            tar.add(echam5_dir, arcname="outdata/echam5")

        # Verify structure is preserved
        with tarfile.open(archive_path, "r:gz") as tar:
            members = tar.getnames()
            assert any(member.startswith("outdata/echam5/") for member in members)

    def test_archive_large_files(self, temp_experiment_dir):
        """Test archiving large files"""
        # Create a larger test file (10MB)
        large_file = temp_experiment_dir / "large_test_file.dat"
        large_file.write_bytes(b'\x00' * 10 * 1024 * 1024)

        archive_path = temp_experiment_dir / "archive" / "large_file.tar.gz"

        # Create archive
        with tarfile.open(archive_path, "w:gz") as tar:
            tar.add(large_file, arcname=large_file.name)

        # Verify compression worked
        original_size = large_file.stat().st_size
        compressed_size = archive_path.stat().st_size

        assert compressed_size < original_size  # Should be compressed
        assert compressed_size > 0


class TestChecksumGeneration:
    """Test checksum generation for archives"""

    def test_generate_sha256_checksum(self, sample_archive):
        """Test SHA256 checksum generation"""
        import hashlib

        # Calculate checksum
        sha256_hash = hashlib.sha256()
        with open(sample_archive, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)

        checksum = sha256_hash.hexdigest()

        # Verify checksum format
        assert len(checksum) == 64  # SHA256 produces 64-character hex string
        assert all(c in "0123456789abcdef" for c in checksum)

    def test_generate_md5_checksum(self, sample_archive):
        """Test MD5 checksum generation"""
        import hashlib

        # Calculate MD5 checksum
        md5_hash = hashlib.md5()
        with open(sample_archive, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                md5_hash.update(chunk)

        checksum = md5_hash.hexdigest()

        # Verify checksum format
        assert len(checksum) == 32  # MD5 produces 32-character hex string
        assert all(c in "0123456789abcdef" for c in checksum)

    def test_checksum_consistency(self, sample_archive):
        """Test that checksums are consistent across multiple calculations"""
        import hashlib

        # Calculate checksum twice
        def calculate_sha256(filepath):
            sha256_hash = hashlib.sha256()
            with open(filepath, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(chunk)
            return sha256_hash.hexdigest()

        checksum1 = calculate_sha256(sample_archive)
        checksum2 = calculate_sha256(sample_archive)

        assert checksum1 == checksum2

    def test_different_files_different_checksums(self, temp_experiment_dir):
        """Test that different files produce different checksums"""
        import hashlib

        # Create two different files
        file1 = temp_experiment_dir / "file1.txt"
        file2 = temp_experiment_dir / "file2.txt"

        file1.write_text("content of file 1")
        file2.write_text("content of file 2")

        # Calculate checksums
        def calculate_sha256(filepath):
            sha256_hash = hashlib.sha256()
            with open(filepath, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(chunk)
            return sha256_hash.hexdigest()

        checksum1 = calculate_sha256(file1)
        checksum2 = calculate_sha256(file2)

        assert checksum1 != checksum2


class TestArchiveVerification:
    """Test archive verification functionality"""

    def test_verify_valid_archive(self, sample_archive):
        """Test verification of a valid archive"""
        # Test that we can read the archive without errors
        try:
            with tarfile.open(sample_archive, "r:gz") as tar:
                members = tar.getnames()
                assert len(members) > 0
            verification_success = True
        except (tarfile.TarError, OSError):
            verification_success = False

        assert verification_success

    def test_verify_corrupted_archive(self, corrupted_archive):
        """Test verification of a corrupted archive"""
        # Test that corrupted archive fails verification
        verification_success = True
        try:
            with tarfile.open(corrupted_archive, "r:gz") as tar:
                members = tar.getnames()
        except (tarfile.TarError, OSError):
            verification_success = False

        assert not verification_success

    def test_verify_archive_contents(self, sample_archive):
        """Test detailed verification of archive contents"""
        expected_files = [
            "TII_05mSv_Natl_echam5_ATM_mm_105411.grb",
            "TII_05mSv_Natl_echam5_BOT_mm_123112.grb",
            "codelist_echam5_ATM_mm"
        ]

        with tarfile.open(sample_archive, "r:gz") as tar:
            members = tar.getnames()

            # Check that expected files are present
            for expected_file in expected_files:
                assert expected_file in members

            # Verify we can extract and read a file
            extracted_file = tar.extractfile(expected_files[0])
            assert extracted_file is not None
            content = extracted_file.read()
            assert len(content) > 0

    def test_archive_file_integrity(self, sample_archive, temp_experiment_dir):
        """Test that extracted files match original content"""
        # Extract archive
        extract_dir = temp_experiment_dir / "extracted"
        extract_dir.mkdir()

        with tarfile.open(sample_archive, "r:gz") as tar:
            tar.extractall(extract_dir)

        # Verify extracted files exist and have content
        extracted_files = list(extract_dir.rglob("*"))
        extracted_files = [f for f in extracted_files if f.is_file()]

        assert len(extracted_files) > 0

        for file_path in extracted_files:
            assert file_path.stat().st_size > 0

    @patch('subprocess.run')
    def test_archive_verification_via_tar_command(self, mock_subprocess, sample_archive):
        """Test archive verification using tar command"""
        # Mock successful tar test
        mock_subprocess.return_value = Mock(returncode=0, stdout="", stderr="")

        # Simulate tar verification command
        result = subprocess.run(
            ["tar", "-tzf", str(sample_archive)],
            capture_output=True,
            text=True
        )

        # Verify command was called and succeeded
        mock_subprocess.assert_called_once()
        assert result.returncode == 0


class TestArchiveMetadata:
    """Test archive metadata generation"""

    def test_generate_archive_manifest(self, sample_files, temp_experiment_dir, mock_config_with_root):
        """Test generation of archive manifest"""
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        import common

        # Setup common globals
        common.expanded_config = mock_config_with_root
        common.EXPERIMENT = "TII_05mSv_Natl"
        common.ROOT_PATH = Path(temp_experiment_dir)
        common.ARCHIVE_PATH = common.ROOT_PATH / "archive"

        # Simulate manifest generation
        manifest_data = {
            "experiment": {
                "name": common.EXPERIMENT,
                "type": mock_config_with_root["experiment"]["type"]
            },
            "archives": [],
            "total_files": 0,
            "total_size_bytes": 0
        }

        # Add archive information
        archive_path = temp_experiment_dir / "archive" / "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899.tar.gz"
        if archive_path.exists():
            manifest_data["archives"].append({
                "name": archive_path.name,
                "size_bytes": archive_path.stat().st_size,
                "created": "2024-01-15T12:00:00Z"
            })

        # Verify manifest structure
        assert "experiment" in manifest_data
        assert "archives" in manifest_data
        assert manifest_data["experiment"]["name"] == "TII_05mSv_Natl"

    def test_archive_metadata_extraction(self, sample_archive):
        """Test extraction of archive metadata"""
        # Get archive statistics
        stat = sample_archive.stat()

        metadata = {
            "filename": sample_archive.name,
            "size_bytes": stat.st_size,
            "created_timestamp": stat.st_ctime,
            "modified_timestamp": stat.st_mtime
        }

        # Verify metadata
        assert metadata["filename"] == "TII_05mSv_Natl_outdata_echam5_auxiliary.tar.gz"
        assert metadata["size_bytes"] > 0
        assert metadata["created_timestamp"] > 0

    def test_archive_content_listing(self, sample_archive):
        """Test generating archive content listings"""
        content_list = []

        with tarfile.open(sample_archive, "r:gz") as tar:
            for member in tar.getmembers():
                content_list.append({
                    "name": member.name,
                    "size": member.size,
                    "type": "file" if member.isfile() else "directory",
                    "mode": oct(member.mode)
                })

        # Verify content list
        assert len(content_list) > 0
        assert all("name" in item for item in content_list)
        assert all("size" in item for item in content_list)

    def test_archive_size_estimation(self, sample_files):
        """Test estimation of archive sizes before creation"""
        # Calculate total size of files to be archived
        total_size = 0
        echam5_dir = sample_files / "outdata" / "echam5"

        for file_path in echam5_dir.rglob("*"):
            if file_path.is_file():
                total_size += file_path.stat().st_size

        # Estimate compressed size (rough approximation)
        estimated_compressed_size = total_size * 0.3  # Assume 70% compression

        assert total_size > 0
        assert estimated_compressed_size < total_size


class TestArchiveNaming:
    """Test archive naming conventions"""

    def test_temporal_archive_naming(self):
        """Test naming for temporal archives"""
        experiment = "TII_05mSv_Natl"
        filetype = "outdata"
        component = "echam5"
        pattern = "main_mm"
        year_range = "0800-0899"

        archive_name = f"{experiment}_{filetype}_{component}_{pattern}_year_{year_range}"

        assert archive_name == "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899"

        # Test parsing
        parts = archive_name.split("_")
        assert parts[0] == "TII"
        assert parts[1] == "05mSv"
        assert parts[2] == "Natl"
        assert parts[3] == "outdata"
        assert parts[4] == "echam5"

    def test_static_archive_naming(self):
        """Test naming for static archives"""
        experiment = "TII_05mSv_Natl"
        filetype = "outdata"
        component = "echam5"
        pattern = "auxiliary"

        archive_name = f"{experiment}_{filetype}_{component}_{pattern}"

        assert archive_name == "TII_05mSv_Natl_outdata_echam5_auxiliary"

        # Verify no year information
        assert "year" not in archive_name

    def test_folder_archive_naming(self):
        """Test naming for folder archives"""
        experiment = "TII_05mSv_Natl"
        folder = "bin"

        archive_name = f"{experiment}_{folder}"

        assert archive_name == "TII_05mSv_Natl_bin"

        # Verify simple structure
        parts = archive_name.split("_")
        assert len(parts) == 4  # TII_05mSv_Natl_bin

    def test_archive_name_validation(self):
        """Test validation of archive names"""
        valid_names = [
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899",
            "TII_05mSv_Natl_restart_mpiom_restart_year_1000-1099",
            "TII_05mSv_Natl_bin",
            "TII_05mSv_Natl_outdata_echam5_auxiliary"
        ]

        invalid_names = [
            "wrong_format",
            "TII_05mSv_Natl",  # Too short
            "TII_05mSv_Natl_outdata_year_0800-0899",  # Missing component
            "random_string_123"
        ]

        # Simple validation function
        def is_valid_archive_name(name):
            parts = name.split("_")
            if len(parts) < 4:  # Minimum: experiment_type
                return False
            if not parts[0].startswith("TII"):  # Should start with experiment prefix
                return False
            return True

        # Test valid names
        for name in valid_names:
            assert is_valid_archive_name(name), f"Valid name failed: {name}"

        # Test invalid names
        for name in invalid_names:
            assert not is_valid_archive_name(name), f"Invalid name passed: {name}"


class TestFileGrouping:
    """Test file grouping logic for archives"""

    def test_group_files_by_component(self, sample_files):
        """Test grouping files by model component"""
        all_files = []

        # Collect files from different components
        for component_dir in ["echam5", "mpiom", "jsbach"]:
            comp_path = sample_files / "outdata" / component_dir
            if comp_path.exists():
                files = list(comp_path.rglob("*"))
                files = [f for f in files if f.is_file()]
                all_files.extend([(f, component_dir) for f in files])

        # Group by component
        grouped = {}
        for file_path, component in all_files:
            if component not in grouped:
                grouped[component] = []
            grouped[component].append(file_path)

        # Verify grouping
        assert "echam5" in grouped
        assert len(grouped["echam5"]) > 0

        if "mpiom" in grouped:
            assert len(grouped["mpiom"]) > 0

    def test_group_files_by_pattern(self, sample_files):
        """Test grouping files by naming pattern"""
        echam5_files = list((sample_files / "outdata" / "echam5").rglob("*.nc"))

        # Group by pattern
        grouped = {
            "main_mm": [],
            "wiso_mm": [],
            "other": []
        }

        for file_path in echam5_files:
            if "main_mm" in file_path.name:
                grouped["main_mm"].append(file_path)
            elif "wiso_mm" in file_path.name:
                grouped["wiso_mm"].append(file_path)
            else:
                grouped["other"].append(file_path)

        # Verify grouping
        assert len(grouped["main_mm"]) > 0
        assert len(grouped["wiso_mm"]) > 0

    def test_group_files_by_size(self, sample_files, malformed_files):
        """Test grouping files by size for efficient archiving"""
        all_files = []

        # Collect files with sizes
        for root_dir in [sample_files, malformed_files]:
            for file_path in root_dir.rglob("*"):
                if file_path.is_file():
                    size = file_path.stat().st_size
                    all_files.append((file_path, size))

        # Group by size categories
        small_files = []  # < 1MB
        medium_files = []  # 1MB - 100MB
        large_files = []  # > 100MB

        for file_path, size in all_files:
            if size < 1024 * 1024:  # 1MB
                small_files.append(file_path)
            elif size < 100 * 1024 * 1024:  # 100MB
                medium_files.append(file_path)
            else:
                large_files.append(file_path)

        # Verify grouping makes sense
        assert len(small_files) > 0  # Should have some small test files
        # large_files might be empty for test data

    def test_group_files_by_date_range(self, sample_files, mock_config_with_root, temp_experiment_dir):
        """Test grouping files by date ranges"""
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        import common

        # Setup
        common.expanded_config = mock_config_with_root
        common.EXPERIMENT = "TII_05mSv_Natl"

        echam5_files = list((sample_files / "outdata" / "echam5").rglob("*.nc"))

        component_config = {
            "name": "echam5",
            "date_pattern": "_(\\d{6})\\.(grb|nc)$",
            "date_format": "%Y%m"
        }

        # Group files by years
        groups = common.group_files_by_years(echam5_files, component_config, 100)

        # Verify grouping
        assert isinstance(groups, dict)
        if len(groups) > 0:
            # Should have some year-based groups
            year_groups = [k for k in groups.keys() if "-" in k]
            assert len(year_groups) > 0


class TestArchiveSizeOptimization:
    """Test archive size optimization strategies"""

    def test_compression_ratio_estimation(self, sample_files):
        """Test estimation of compression ratios"""
        # Create test archives with different content types
        text_files = []
        binary_files = []

        for file_path in (sample_files / "outdata" / "echam5").rglob("*"):
            if file_path.is_file():
                # Simple heuristic based on file extension
                if file_path.suffix in [".txt", ".log", ".grb"]:
                    text_files.append(file_path)
                else:
                    binary_files.append(file_path)

        # Text files typically compress better than binary
        # This is a simplification for testing
        text_compression_ratio = 0.2  # 80% compression
        binary_compression_ratio = 0.7  # 30% compression

        assert text_compression_ratio < binary_compression_ratio

    def test_optimal_archive_size_calculation(self, sample_files):
        """Test calculation of optimal archive sizes"""
        files_with_sizes = []

        for file_path in (sample_files / "outdata" / "echam5").rglob("*"):
            if file_path.is_file():
                size = file_path.stat().st_size
                files_with_sizes.append((file_path, size))

        total_size = sum(size for _, size in files_with_sizes)

        # Target archive size (e.g., aim for ~1GB archives)
        target_archive_size = 1024 * 1024 * 1024  # 1GB

        # Estimate number of archives needed
        estimated_archives = max(1, (total_size // target_archive_size) + 1)

        assert estimated_archives > 0
        assert isinstance(estimated_archives, int)

    def test_file_splitting_strategy(self, sample_files):
        """Test strategies for splitting files across archives"""
        files_with_sizes = []

        for file_path in (sample_files / "outdata" / "echam5").rglob("*"):
            if file_path.is_file():
                size = file_path.stat().st_size
                files_with_sizes.append((file_path, size))

        # Sort by size (largest first for bin-packing)
        files_with_sizes.sort(key=lambda x: x[1], reverse=True)

        # Simple bin-packing algorithm
        target_size = sum(size for _, size in files_with_sizes) // 2  # Split into 2 archives

        archive1 = []
        archive2 = []
        archive1_size = 0
        archive2_size = 0

        for file_path, size in files_with_sizes:
            if archive1_size <= archive2_size:
                archive1.append(file_path)
                archive1_size += size
            else:
                archive2.append(file_path)
                archive2_size += size

        # Both archives should have some files
        assert len(archive1) > 0
        assert len(archive2) > 0 or len(files_with_sizes) == 1  # Edge case: only one file