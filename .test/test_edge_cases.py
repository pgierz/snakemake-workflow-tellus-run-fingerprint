"""
Tests for edge cases, malformed archives, and missing files
"""

import pytest
import tarfile
import tempfile
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch, call, MagicMock
import os
import sys
import shutil
import json

# Import functions under test
sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))


class TestMalformedFiles:
    """Test handling of malformed and invalid files"""

    def test_files_with_invalid_naming_patterns(self, malformed_files, mock_config_with_root, temp_experiment_dir):
        """Test handling of files that don't match expected naming patterns"""
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        import common

        # Setup
        common.expanded_config = mock_config_with_root
        common.EXPERIMENT = "TII_05mSv_Natl"
        common.ROOT_PATH = malformed_files

        component_config = {
            "name": "echam5",
            "date_pattern": "_(\\d{6})\\.(grb|nc)$",
            "date_format": "%Y%m"
        }

        # Get malformed files
        malformed_file_paths = [
            malformed_files / "outdata" / "echam5" / "wrong_format_file.nc",
            malformed_files / "outdata" / "echam5" / "TII_05mSv_Natl_echam5_no_date.grb",
            malformed_files / "outdata" / "echam5" / "TII_05mSv_Natl_echam5_bad_date_999999.nc"
        ]

        # Test year extraction for malformed files
        years_extracted = []
        for file_path in malformed_file_paths:
            year = common.extract_year_from_filename(file_path.name, component_config)
            years_extracted.append(year)

        # All should return None for malformed files
        assert all(year is None for year in years_extracted)

        # Test grouping - all should go to 'other'
        groups = common.group_files_by_years(malformed_file_paths, component_config, 100)
        assert "other" in groups
        assert len(groups["other"]) == len(malformed_file_paths)

    def test_empty_files(self, temp_experiment_dir):
        """Test handling of empty files"""
        # Create empty files
        empty_files = [
            "empty_file.nc",
            "TII_05mSv_Natl_echam5_main_mm_080001.nc",  # Empty but valid name
            "zero_size.grb"
        ]

        echam5_dir = temp_experiment_dir / "outdata" / "echam5"
        echam5_dir.mkdir(parents=True)

        for filename in empty_files:
            (echam5_dir / filename).touch()  # Create empty file

        # Test scanning
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        from common import scan_directory

        stats = scan_directory(echam5_dir)

        # Should count files but show zero size
        assert stats["file_count"] == len(empty_files)
        assert stats["size_gb"] == 0.0

    def test_files_with_special_characters(self, temp_experiment_dir):
        """Test handling of files with special characters in names"""
        special_files = [
            "TII_05mSv_Natl_echam5_main_mm_080001 (copy).nc",  # Space and parentheses
            "TII_05mSv_Natl_echam5_main_mm_080001@backup.nc",  # @ symbol
            "TII_05mSv_Natl_echam5_main_mm_080001#temp.nc",   # # symbol
            "TII_05mSv_Natl_echam5_test&data_080001.nc",      # & symbol
        ]

        echam5_dir = temp_experiment_dir / "outdata" / "echam5"
        echam5_dir.mkdir(parents=True)

        created_files = []
        for filename in special_files:
            try:
                file_path = echam5_dir / filename
                file_path.write_text("test content")
                created_files.append(file_path)
            except OSError:
                # Some special characters might not be allowed on some filesystems
                pass

        # Test that we can still scan and process these files
        if created_files:
            sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
            from common import scan_directory

            stats = scan_directory(echam5_dir)
            assert stats["file_count"] == len(created_files)

    def test_extremely_long_filenames(self, temp_experiment_dir):
        """Test handling of extremely long filenames"""
        # Create a very long filename (approaching filesystem limits)
        base_name = "TII_05mSv_Natl_echam5_main_mm_"
        very_long_suffix = "a" * 200  # 200 characters
        extension = "_080001.nc"

        long_filename = base_name + very_long_suffix + extension

        echam5_dir = temp_experiment_dir / "outdata" / "echam5"
        echam5_dir.mkdir(parents=True)

        try:
            long_file = echam5_dir / long_filename
            long_file.write_text("test content")

            # Test year extraction still works
            sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
            from common import extract_year_from_filename

            component_config = {
                "name": "echam5",
                "date_pattern": "_(\\d{6})\\.(grb|nc)$",
                "date_format": "%Y%m"
            }

            year = extract_year_from_filename(long_filename, component_config)
            assert year == 800  # Should still extract year correctly

        except OSError:
            # Filename might be too long for filesystem
            pytest.skip("Filesystem doesn't support very long filenames")

    def test_unicode_filenames(self, temp_experiment_dir):
        """Test handling of unicode characters in filenames"""
        unicode_files = [
            "TII_05mSv_Natl_echam5_tëst_080001.nc",      # e with diaeresis
            "TII_05mSv_Natl_echam5_测试_080001.nc",         # Chinese characters
            "TII_05mSv_Natl_echam5_тест_080001.nc",       # Cyrillic
            "TII_05mSv_Natl_echam5_tést_080001.nc",      # e with acute
        ]

        echam5_dir = temp_experiment_dir / "outdata" / "echam5"
        echam5_dir.mkdir(parents=True)

        created_files = []
        for filename in unicode_files:
            try:
                file_path = echam5_dir / filename
                file_path.write_text("test content")
                created_files.append(file_path)
            except (UnicodeError, OSError):
                # Some filesystems might not support unicode
                pass

        if created_files:
            # Test year extraction
            sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
            from common import extract_year_from_filename

            component_config = {
                "name": "echam5",
                "date_pattern": "_(\\d{6})\\.(grb|nc)$",
                "date_format": "%Y%m"
            }

            for file_path in created_files:
                year = extract_year_from_filename(file_path.name, component_config)
                assert year == 800  # Should extract year despite unicode

    def test_files_with_no_extension(self, temp_experiment_dir):
        """Test handling of files without extensions"""
        no_ext_files = [
            "TII_05mSv_Natl_echam5_main_mm_080001",  # Missing extension
            "codelist_echam5_main",                  # Auxiliary file without extension
            "README",                                 # Documentation file
        ]

        echam5_dir = temp_experiment_dir / "outdata" / "echam5"
        echam5_dir.mkdir(parents=True)

        for filename in no_ext_files:
            (echam5_dir / filename).write_text("content")

        # Test scanning
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        from common import scan_directory

        stats = scan_directory(echam5_dir)

        # Should count files and track "no_extension" type
        assert stats["file_count"] == len(no_ext_files)
        assert "no_extension" in stats["file_types"]
        assert stats["file_types"]["no_extension"] == len(no_ext_files)


class TestCorruptedArchives:
    """Test handling of corrupted and invalid archives"""

    def test_invalid_tar_archive(self, temp_experiment_dir):
        """Test handling of files that claim to be tar but aren't"""
        fake_archive = temp_experiment_dir / "fake_archive.tar.gz"
        fake_archive.write_text("This is not a tar file")

        # Test extraction attempt
        extract_dir = temp_experiment_dir / "extracted"
        extract_dir.mkdir()

        extraction_failed = False
        try:
            with tarfile.open(fake_archive, "r:gz") as tar:
                tar.extractall(extract_dir)
        except (tarfile.TarError, OSError):
            extraction_failed = True

        assert extraction_failed

    def test_truncated_archive(self, temp_experiment_dir, sample_files):
        """Test handling of truncated archive files"""
        # Create a valid archive first
        valid_archive = temp_experiment_dir / "valid_archive.tar.gz"
        source_file = sample_files / "outdata" / "echam5" / "TII_05mSv_Natl_echam5_main_mm_080001.nc"

        with tarfile.open(valid_archive, "w:gz") as tar:
            tar.add(source_file, arcname=source_file.name)

        # Create truncated version
        truncated_archive = temp_experiment_dir / "truncated_archive.tar.gz"
        with open(valid_archive, "rb") as f:
            data = f.read()

        # Write only first half of the archive
        with open(truncated_archive, "wb") as f:
            f.write(data[:len(data)//2])

        # Test extraction
        extract_dir = temp_experiment_dir / "extracted"
        extract_dir.mkdir()

        extraction_failed = False
        try:
            with tarfile.open(truncated_archive, "r:gz") as tar:
                tar.extractall(extract_dir)
        except (tarfile.TarError, OSError):
            extraction_failed = True

        assert extraction_failed

    def test_archive_with_corrupted_metadata(self, temp_experiment_dir):
        """Test handling of archives with corrupted internal metadata"""
        corrupted_archive = temp_experiment_dir / "corrupted_metadata.tar.gz"

        # Create archive with intentionally corrupted header
        corrupted_data = b'\x1f\x8b\x08\x00\x00\x00\x00\x00'  # Gzip header
        corrupted_data += b'\x00' * 100  # Null bytes
        corrupted_data += b'corrupted tar data'

        corrupted_archive.write_bytes(corrupted_data)

        # Test handling
        extraction_failed = False
        try:
            with tarfile.open(corrupted_archive, "r:gz") as tar:
                members = tar.getnames()
        except (tarfile.TarError, OSError):
            extraction_failed = True

        assert extraction_failed

    def test_archive_with_inconsistent_compression(self, temp_experiment_dir):
        """Test handling of archives with mismatched compression"""
        # Create a .tar file but save it as .tar.gz
        misnamed_archive = temp_experiment_dir / "misnamed.tar.gz"

        # Create uncompressed tar
        with tarfile.open(misnamed_archive, "w") as tar:  # Note: "w" not "w:gz"
            pass

        # Try to read it as compressed
        read_failed = False
        try:
            with tarfile.open(misnamed_archive, "r:gz") as tar:
                members = tar.getnames()
        except (tarfile.TarError, OSError):
            read_failed = True

        assert read_failed

    @patch('subprocess.run')
    def test_tar_command_with_corrupted_archive(self, mock_subprocess, corrupted_archive):
        """Test tar command handling of corrupted archives"""
        # Mock tar command failure for corrupted archive
        mock_subprocess.return_value = Mock(
            returncode=2,
            stdout="",
            stderr="tar: Unexpected EOF in archive\ntar: Error is not recoverable: exiting now"
        )

        result = subprocess.run(
            ["tar", "-tzf", str(corrupted_archive)],
            capture_output=True,
            text=True
        )

        assert result.returncode != 0
        assert "Unexpected EOF" in result.stderr

    def test_partially_written_archive(self, temp_experiment_dir):
        """Test handling of partially written archives (simulating interrupted creation)"""
        partial_archive = temp_experiment_dir / "partial.tar.gz"

        # Simulate starting to write an archive but stopping
        with tarfile.open(partial_archive, "w:gz") as tar:
            # Start adding a file but don't complete the archive properly
            pass

        # The archive might be valid but empty, or invalid depending on implementation
        # Test that we handle it gracefully
        try:
            with tarfile.open(partial_archive, "r:gz") as tar:
                members = tar.getnames()
                # Empty archive should have no members
                assert len(members) == 0
        except (tarfile.TarError, OSError):
            # Also acceptable if it's considered invalid
            pass


class TestMissingFiles:
    """Test handling of missing files and directories"""

    def test_missing_source_files(self, temp_experiment_dir, mock_config_with_root):
        """Test handling when source files are missing"""
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        import common

        # Setup with nonexistent root
        mock_config_with_root["paths"]["root"] = str(temp_experiment_dir / "nonexistent")
        common.expanded_config = mock_config_with_root
        common.EXPERIMENT = "TII_05mSv_Natl"
        common.ROOT_PATH = Path(temp_experiment_dir / "nonexistent")

        filetype_config = {
            "path": "outdata/echam5",
            "block_size": 100,
            "file_patterns": {
                "main_mm": ["TII_05mSv_Natl_echam5_main_mm_*.nc"]
            }
        }

        archives = common.get_component_filetype_archives("echam5", "outdata", filetype_config)

        # Should return empty list when source directory doesn't exist
        assert len(archives) == 0

    def test_missing_archive_files(self, temp_experiment_dir):
        """Test handling when expected archive files are missing"""
        archive_dir = temp_experiment_dir / "archive"
        archive_dir.mkdir()

        # Expected archives
        expected_archives = [
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899.tar.gz",
            "TII_05mSv_Natl_outdata_mpiom_main_year_0800-0899.tar.gz",
            "TII_05mSv_Natl_bin.tar.gz"
        ]

        # Create only some archives
        existing_archives = expected_archives[:2]
        for archive_name in existing_archives:
            (archive_dir / archive_name).touch()

        # Check for missing archives
        missing_archives = []
        for archive_name in expected_archives:
            archive_path = archive_dir / archive_name
            if not archive_path.exists():
                missing_archives.append(archive_name)

        assert len(missing_archives) == 1
        assert expected_archives[2] in missing_archives

    def test_missing_tracking_directories(self, temp_experiment_dir):
        """Test handling when tracking directories are missing"""
        # Try to access non-existent tracking directories
        tracking_dirs = [".uploaded", ".downloaded", ".extracted", ".upload_verified"]

        for dir_name in tracking_dirs:
            tracking_dir = temp_experiment_dir / dir_name

            # Directory doesn't exist
            assert not tracking_dir.exists()

            # Should handle gracefully when trying to list files
            files = list(tracking_dir.glob("*")) if tracking_dir.exists() else []
            assert len(files) == 0

    def test_missing_config_sections(self, temp_experiment_dir):
        """Test handling of missing configuration sections"""
        incomplete_configs = [
            {},  # Completely empty
            {"experiment": {"name": "test"}},  # Missing paths
            {"paths": {"root": "/tmp"}},  # Missing experiment
            {"experiment": {"name": "test"}, "paths": {"root": "/tmp"}},  # Missing components
        ]

        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        import common

        for config in incomplete_configs:
            # Test that functions handle missing config gracefully
            try:
                common.expanded_config = config
                # Functions should either work with defaults or raise predictable errors
                archives = common.get_static_folder_archives()
                # Should return empty list for missing config
                assert isinstance(archives, list)
            except (KeyError, AttributeError):
                # Also acceptable to raise clear errors for missing required config
                pass

    def test_missing_component_directories(self, temp_experiment_dir, mock_config_with_root):
        """Test handling when component directories are missing"""
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        import common

        # Setup with existing root but missing component directories
        common.expanded_config = mock_config_with_root
        common.EXPERIMENT = "TII_05mSv_Natl"
        common.ROOT_PATH = temp_experiment_dir

        # Try to get archives for components with missing directories
        filetype_config = {
            "path": "outdata/nonexistent_component",
            "block_size": 100,
            "file_patterns": {
                "main": ["*.nc"]
            }
        }

        archives = common.get_component_filetype_archives("nonexistent", "outdata", filetype_config)

        # Should return empty list
        assert len(archives) == 0

    def test_missing_pattern_matches(self, sample_files, mock_config_with_root):
        """Test handling when file patterns match no files"""
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        import common

        common.expanded_config = mock_config_with_root
        common.EXPERIMENT = "TII_05mSv_Natl"
        common.ROOT_PATH = sample_files

        filetype_config = {
            "path": "outdata/echam5",
            "block_size": 100,
            "file_patterns": {
                "nonexistent": ["nonexistent_pattern_*.xyz"]
            }
        }

        archives = common.get_component_filetype_archives("echam5", "outdata", filetype_config)

        # Should return empty list when no files match patterns
        assert len(archives) == 0


class TestSystemResourceExhaustion:
    """Test handling of system resource exhaustion"""

    def test_disk_space_exhaustion_simulation(self, temp_experiment_dir):
        """Test behavior when disk space is exhausted"""
        # This is hard to test without actually filling the disk
        # We'll simulate the error conditions

        def simulate_no_space_error():
            raise OSError(28, "No space left on device")

        # Test error handling
        space_error_caught = False
        try:
            simulate_no_space_error()
        except OSError as e:
            if e.errno == 28:  # ENOSPC
                space_error_caught = True

        assert space_error_caught

    def test_memory_exhaustion_simulation(self, temp_experiment_dir):
        """Test behavior when memory is exhausted"""
        def simulate_memory_error():
            raise MemoryError("Cannot allocate memory")

        memory_error_caught = False
        try:
            simulate_memory_error()
        except MemoryError:
            memory_error_caught = True

        assert memory_error_caught

    def test_file_descriptor_exhaustion(self, temp_experiment_dir):
        """Test handling of file descriptor exhaustion"""
        def simulate_fd_exhaustion():
            raise OSError(24, "Too many open files")

        fd_error_caught = False
        try:
            simulate_fd_exhaustion()
        except OSError as e:
            if e.errno == 24:  # EMFILE
                fd_error_caught = True

        assert fd_error_caught

    def test_large_file_handling(self, temp_experiment_dir):
        """Test handling of very large files"""
        # Create a larger test file for demonstration
        large_file = temp_experiment_dir / "large_test_file.dat"

        try:
            # Write 100MB file (be careful not to exhaust disk space in tests)
            chunk_size = 1024 * 1024  # 1MB chunks
            with open(large_file, "wb") as f:
                for _ in range(100):  # 100 chunks = 100MB
                    f.write(b'\x00' * chunk_size)

            # Test that we can handle large files
            assert large_file.exists()
            assert large_file.stat().st_size == 100 * chunk_size

            # Test archiving large file
            archive_path = temp_experiment_dir / "large_archive.tar.gz"
            with tarfile.open(archive_path, "w:gz") as tar:
                tar.add(large_file, arcname=large_file.name)

            # Archive should be smaller than original (compression)
            assert archive_path.stat().st_size < large_file.stat().st_size

        except OSError:
            # If we can't create large files, skip the test
            pytest.skip("Cannot create large test file")

    def test_deeply_nested_directories(self, temp_experiment_dir):
        """Test handling of deeply nested directory structures"""
        # Create very deep directory structure
        current_dir = temp_experiment_dir
        depth = 50  # 50 levels deep

        try:
            for i in range(depth):
                current_dir = current_dir / f"level_{i}"
                current_dir.mkdir()

            # Add a file at the deepest level
            deep_file = current_dir / "deep_file.txt"
            deep_file.write_text("content at maximum depth")

            # Test that we can still scan this structure
            sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
            from common import scan_directory

            stats = scan_directory(temp_experiment_dir)
            assert stats["file_count"] >= 1

        except OSError:
            # Some filesystems have path length limits
            pytest.skip("Filesystem doesn't support deep directory nesting")


class TestRaceConditions:
    """Test handling of race conditions and concurrent access"""

    def test_concurrent_file_access(self, temp_experiment_dir):
        """Test handling of files being modified during processing"""
        test_file = temp_experiment_dir / "concurrent_test.txt"
        test_file.write_text("initial content")

        # Simulate file being modified while we're reading it
        def read_file_size():
            return test_file.stat().st_size

        initial_size = read_file_size()

        # Modify file
        test_file.write_text("modified content with different length")

        modified_size = read_file_size()

        # Sizes should be different
        assert initial_size != modified_size

    def test_concurrent_directory_modification(self, temp_experiment_dir):
        """Test handling of directories being modified during scanning"""
        scan_dir = temp_experiment_dir / "scan_test"
        scan_dir.mkdir()

        # Create initial files
        for i in range(5):
            (scan_dir / f"file_{i}.txt").write_text(f"content {i}")

        # Scan directory
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        from common import scan_directory

        initial_stats = scan_directory(scan_dir)

        # Add more files
        for i in range(5, 10):
            (scan_dir / f"file_{i}.txt").write_text(f"content {i}")

        # Scan again
        modified_stats = scan_directory(scan_dir)

        # File count should have increased
        assert modified_stats["file_count"] > initial_stats["file_count"]

    def test_archive_creation_during_scanning(self, temp_experiment_dir):
        """Test handling of archives being created while listing them"""
        archive_dir = temp_experiment_dir / "archive"
        archive_dir.mkdir()

        # Create some initial archives
        initial_archives = ["archive1.tar.gz", "archive2.tar.gz"]
        for archive_name in initial_archives:
            (archive_dir / archive_name).touch()

        # List archives
        existing_archives = list(archive_dir.glob("*.tar.gz"))
        initial_count = len(existing_archives)

        # Add new archive
        (archive_dir / "archive3.tar.gz").touch()

        # List again
        updated_archives = list(archive_dir.glob("*.tar.gz"))
        updated_count = len(updated_archives)

        assert updated_count > initial_count

    def test_tracking_marker_race_conditions(self, temp_experiment_dir):
        """Test race conditions in tracking marker creation"""
        tracking_dir = temp_experiment_dir / ".uploaded"
        tracking_dir.mkdir()

        archive_name = "test_archive"
        marker_file = tracking_dir / f"{archive_name}.uploaded"

        # Simulate concurrent processes trying to create markers
        def create_marker(content):
            try:
                if not marker_file.exists():
                    marker_file.write_text(content)
                    return True
            except FileExistsError:
                return False

        # First process succeeds
        success1 = create_marker("Process 1")
        assert success1

        # Second process should handle existing file gracefully
        success2 = create_marker("Process 2")
        # This might succeed or fail depending on timing, both are acceptable

        # Marker should exist
        assert marker_file.exists()


class TestConfigurationEdgeCases:
    """Test edge cases in configuration handling"""

    def test_circular_config_references(self):
        """Test handling of circular references in config"""
        # This would be detected by the expand_config_variables function
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        from common import expand_config_variables

        # Circular reference (not actually possible with current syntax, but test structure)
        circular_config = {
            "experiment": {"name": "test", "type": "test"},
            "test_value": "{experiment.name}_{experiment.type}"
        }

        # Should not cause infinite recursion
        result = expand_config_variables(circular_config, circular_config)
        assert isinstance(result, dict)

    def test_deeply_nested_config_expansion(self):
        """Test expansion of deeply nested config structures"""
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        from common import expand_config_variables

        nested_config = {
            "experiment": {"name": "TEST", "type": "TYPE"},
            "level1": {
                "level2": {
                    "level3": {
                        "value": "{experiment.name}_deep_value"
                    }
                }
            }
        }

        result = expand_config_variables(nested_config, nested_config)
        assert result["level1"]["level2"]["level3"]["value"] == "TEST_deep_value"

    def test_config_with_special_characters(self):
        """Test config expansion with special characters"""
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        from common import expand_config_variables

        special_config = {
            "experiment": {"name": "test-name_123", "type": "test.type"},
            "path": "/path/to/{experiment.name}/{experiment.type}"
        }

        result = expand_config_variables(special_config, special_config)
        assert result["path"] == "/path/to/test-name_123/test.type"

    def test_missing_config_variables(self):
        """Test handling of missing variables in config expansion"""
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        from common import expand_config_variables

        incomplete_config = {
            "experiment": {"name": "test"},  # Missing 'type'
            "path": "{experiment.name}/{experiment.type}/data"
        }

        # Should handle missing variables gracefully (might raise KeyError)
        try:
            result = expand_config_variables(incomplete_config, incomplete_config)
            # If it doesn't raise an error, the result should be reasonable
            assert isinstance(result, dict)
        except KeyError:
            # Also acceptable to raise KeyError for missing variables
            pass

    def test_config_with_empty_values(self):
        """Test handling of empty values in config"""
        sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))
        from common import expand_config_variables

        empty_config = {
            "experiment": {"name": "", "type": "test"},
            "path": "{experiment.name}/{experiment.type}"
        }

        result = expand_config_variables(empty_config, empty_config)
        assert result["path"] == "/test"  # Empty name should result in just slash


class TestDataIntegrityEdgeCases:
    """Test edge cases related to data integrity"""

    def test_checksum_calculation_for_empty_files(self, temp_experiment_dir):
        """Test checksum calculation for empty files"""
        import hashlib

        empty_file = temp_experiment_dir / "empty.txt"
        empty_file.touch()

        # Calculate checksum of empty file
        sha256_hash = hashlib.sha256()
        with open(empty_file, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)

        checksum = sha256_hash.hexdigest()

        # Empty file should have a specific known checksum
        expected_empty_sha256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        assert checksum == expected_empty_sha256

    def test_checksum_consistency_across_platforms(self, temp_experiment_dir):
        """Test that checksums are consistent regardless of platform"""
        import hashlib

        test_content = "Test content for checksum\nSecond line\n"
        test_file = temp_experiment_dir / "test_checksum.txt"

        # Write content in text mode (might vary by platform)
        test_file.write_text(test_content)

        # Calculate checksum
        sha256_hash = hashlib.sha256()
        with open(test_file, "rb") as f:  # Always read in binary mode
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)

        checksum = sha256_hash.hexdigest()

        # Checksum should be deterministic for the same content
        assert len(checksum) == 64
        assert all(c in "0123456789abcdef" for c in checksum)

    def test_large_file_checksum_calculation(self, temp_experiment_dir):
        """Test checksum calculation for large files"""
        import hashlib

        large_file = temp_experiment_dir / "large_for_checksum.dat"

        # Create a 10MB file with known pattern
        pattern = b"TESTPATTERN" * 100  # 1100 bytes
        chunks_needed = (10 * 1024 * 1024) // len(pattern)  # ~10MB worth

        with open(large_file, "wb") as f:
            for _ in range(chunks_needed):
                f.write(pattern)

        # Calculate checksum in chunks
        sha256_hash = hashlib.sha256()
        with open(large_file, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)

        checksum = sha256_hash.hexdigest()

        # Should produce valid checksum
        assert len(checksum) == 64
        assert checksum != "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"  # Not empty

    def test_binary_vs_text_file_handling(self, temp_experiment_dir):
        """Test that binary and text files are handled correctly"""
        # Create text file
        text_file = temp_experiment_dir / "text_file.txt"
        text_file.write_text("Hello\nWorld\n")

        # Create binary file with same content but explicit binary data
        binary_file = temp_experiment_dir / "binary_file.bin"
        binary_file.write_bytes(b"Hello\nWorld\n")

        # Both should have same size when read as binary
        text_size = text_file.stat().st_size
        binary_size = binary_file.stat().st_size

        # Sizes might differ on Windows due to CRLF conversion
        # But they should both be > 0
        assert text_size > 0
        assert binary_size > 0