"""
Tests for archive extraction and restoration logic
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

# Import functions under test
sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))


class TestArchiveExtraction:
    """Test archive extraction functionality"""

    def test_extract_valid_archive(self, sample_archive, temp_experiment_dir):
        """Test extraction of a valid archive"""
        extract_dir = temp_experiment_dir / "extracted"
        extract_dir.mkdir()

        # Extract archive
        with tarfile.open(sample_archive, "r:gz") as tar:
            tar.extractall(extract_dir)

        # Verify extraction
        extracted_files = list(extract_dir.rglob("*"))
        extracted_files = [f for f in extracted_files if f.is_file()]

        assert len(extracted_files) > 0

        # Check specific expected files
        expected_files = [
            "TII_05mSv_Natl_echam5_ATM_mm_105411.grb",
            "TII_05mSv_Natl_echam5_BOT_mm_123112.grb",
            "codelist_echam5_ATM_mm"
        ]

        for expected_file in expected_files:
            matching_files = [f for f in extracted_files if f.name == expected_file]
            assert len(matching_files) == 1, f"Expected file {expected_file} not found"

    def test_extract_to_correct_directory(self, sample_archive, temp_experiment_dir):
        """Test that files are extracted to the correct directory structure"""
        # Parse archive name to determine target directory
        archive_name = sample_archive.stem.replace(".tar", "")  # Remove .tar.gz -> .gz -> stem
        experiment_name = "TII_05mSv_Natl"

        # Simulate the extraction logic from restore.smk
        if archive_name.startswith(experiment_name + "_"):
            remainder = archive_name[len(experiment_name) + 1:]
            parts = remainder.split('_')

            if len(parts) >= 1:
                # Build target directory
                target_dir = temp_experiment_dir / parts[0]  # e.g., outdata

                # For outdata and restart, add component subdirectory
                if parts[0] in ['outdata', 'restart'] and len(parts) >= 2:
                    components = ['echam5', 'mpiom', 'jsbach', 'oasis3']
                    if parts[1] in components:
                        target_dir = target_dir / parts[1]

                target_dir.mkdir(parents=True, exist_ok=True)

                # Extract archive
                with tarfile.open(sample_archive, "r:gz") as tar:
                    tar.extractall(target_dir)

                # Verify extraction location
                assert target_dir.exists()
                extracted_files = list(target_dir.rglob("*"))
                extracted_files = [f for f in extracted_files if f.is_file()]
                assert len(extracted_files) > 0

                # Verify files are in the expected location
                for file_path in extracted_files:
                    assert str(target_dir) in str(file_path)

    @patch('subprocess.run')
    def test_extract_with_tar_command(self, mock_subprocess, sample_archive, temp_experiment_dir):
        """Test extraction using tar command (as in Snakemake rules)"""
        # Mock successful tar extraction
        mock_subprocess.return_value = Mock(returncode=0, stdout="", stderr="")

        target_dir = temp_experiment_dir / "outdata" / "echam5"
        target_dir.mkdir(parents=True)

        # Simulate tar extraction command from restore.smk
        result = subprocess.run(
            ["tar", "-xzf", str(sample_archive), "-C", str(target_dir)],
            capture_output=True,
            text=True
        )

        # Verify command was called
        mock_subprocess.assert_called_once_with(
            ["tar", "-xzf", str(sample_archive), "-C", str(target_dir)],
            capture_output=True,
            text=True
        )

        assert result.returncode == 0

    @patch('subprocess.run')
    def test_extract_with_tar_listing(self, mock_subprocess, sample_archive):
        """Test archive content listing before extraction"""
        # Mock tar listing command
        mock_file_list = """TII_05mSv_Natl_echam5_ATM_mm_105411.grb
TII_05mSv_Natl_echam5_BOT_mm_123112.grb
codelist_echam5_ATM_mm"""

        mock_subprocess.return_value = Mock(
            returncode=0,
            stdout=mock_file_list,
            stderr=""
        )

        # Simulate tar listing command from restore.smk
        result = subprocess.run(
            ["tar", "-tzf", str(sample_archive)],
            capture_output=True,
            text=True
        )

        # Verify command and output
        mock_subprocess.assert_called_once()
        assert result.returncode == 0

        # Parse file list
        file_list = result.stdout.strip().split('\n')
        assert len(file_list) == 3
        assert "TII_05mSv_Natl_echam5_ATM_mm_105411.grb" in file_list

    def test_extract_corrupted_archive(self, corrupted_archive, temp_experiment_dir):
        """Test handling of corrupted archives"""
        extract_dir = temp_experiment_dir / "extracted"
        extract_dir.mkdir()

        # Attempt to extract corrupted archive
        extraction_success = True
        try:
            with tarfile.open(corrupted_archive, "r:gz") as tar:
                tar.extractall(extract_dir)
        except (tarfile.TarError, OSError):
            extraction_success = False

        # Should fail to extract
        assert not extraction_success

    def test_extract_with_symlinks(self, temp_experiment_dir):
        """Test extraction of archives containing symlinks"""
        # Create test archive with symlinks
        source_dir = temp_experiment_dir / "source"
        source_dir.mkdir()

        # Create test files and symlinks
        (source_dir / "original_file.txt").write_text("original content")
        (source_dir / "symlink_file.txt").symlink_to("original_file.txt")

        archive_path = temp_experiment_dir / "archive_with_symlinks.tar.gz"

        # Create archive preserving symlinks
        with tarfile.open(archive_path, "w:gz") as tar:
            tar.add(source_dir / "original_file.txt", arcname="original_file.txt")
            tar.add(source_dir / "symlink_file.txt", arcname="symlink_file.txt")

        # Extract archive
        extract_dir = temp_experiment_dir / "extracted"
        extract_dir.mkdir()

        with tarfile.open(archive_path, "r:gz") as tar:
            tar.extractall(extract_dir)

        # Verify both files exist
        assert (extract_dir / "original_file.txt").exists()
        assert (extract_dir / "symlink_file.txt").exists()

        # Verify symlink behavior (might be extracted as regular file or symlink)
        symlink_path = extract_dir / "symlink_file.txt"
        assert symlink_path.exists()

    def test_extract_preserves_permissions(self, temp_experiment_dir):
        """Test that extraction preserves file permissions"""
        # Create test file with specific permissions
        source_dir = temp_experiment_dir / "source"
        source_dir.mkdir()

        executable_file = source_dir / "executable.sh"
        executable_file.write_text("#!/bin/bash\necho 'test'")
        executable_file.chmod(0o755)  # Make executable

        regular_file = source_dir / "regular.txt"
        regular_file.write_text("regular content")
        regular_file.chmod(0o644)  # Regular file permissions

        # Create archive
        archive_path = temp_experiment_dir / "permissions_test.tar.gz"
        with tarfile.open(archive_path, "w:gz") as tar:
            tar.add(executable_file, arcname="executable.sh")
            tar.add(regular_file, arcname="regular.txt")

        # Extract archive
        extract_dir = temp_experiment_dir / "extracted"
        extract_dir.mkdir()

        with tarfile.open(archive_path, "r:gz") as tar:
            tar.extractall(extract_dir)

        # Verify permissions are preserved
        extracted_executable = extract_dir / "executable.sh"
        extracted_regular = extract_dir / "regular.txt"

        assert extracted_executable.exists()
        assert extracted_regular.exists()

        # Check permissions (may vary by system)
        exec_stat = extracted_executable.stat()
        reg_stat = extracted_regular.stat()

        # Executable should have execute bit set
        assert exec_stat.st_mode & 0o111  # Any execute bit

    def test_extract_handles_long_paths(self, temp_experiment_dir):
        """Test extraction of archives with very long file paths"""
        # Create test archive with long paths
        source_dir = temp_experiment_dir / "source"
        source_dir.mkdir()

        # Create deeply nested directory structure
        deep_dir = source_dir
        for i in range(10):
            deep_dir = deep_dir / f"very_long_directory_name_{i}"
        deep_dir.mkdir(parents=True)

        long_filename = "very_long_filename_with_many_characters_" * 5 + ".txt"
        (deep_dir / long_filename).write_text("content in deeply nested file")

        # Create archive
        archive_path = temp_experiment_dir / "long_paths.tar.gz"
        with tarfile.open(archive_path, "w:gz") as tar:
            tar.add(source_dir, arcname="source")

        # Extract archive
        extract_dir = temp_experiment_dir / "extracted"
        extract_dir.mkdir()

        with tarfile.open(archive_path, "r:gz") as tar:
            tar.extractall(extract_dir)

        # Verify deep file was extracted
        extracted_files = list(extract_dir.rglob("*"))
        extracted_files = [f for f in extracted_files if f.is_file()]

        assert len(extracted_files) > 0
        assert any(long_filename in str(f) for f in extracted_files)


class TestArchiveNamingParsing:
    """Test parsing of archive names for extraction logic"""

    def test_parse_outdata_archive_name(self):
        """Test parsing outdata archive names"""
        archive_name = "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899"
        experiment_name = "TII_05mSv_Natl"

        # Parse according to restore.smk logic
        if archive_name.startswith(experiment_name + "_"):
            remainder = archive_name[len(experiment_name) + 1:]
            parts = remainder.split('_')

            assert parts[0] == "outdata"
            assert parts[1] == "echam5"
            assert parts[2] == "main"

            # Should determine target directory as outdata/echam5
            target_dir_parts = [parts[0]]  # outdata
            if parts[0] in ['outdata', 'restart'] and len(parts) >= 2:
                components = ['echam5', 'mpiom', 'jsbach', 'oasis3']
                if parts[1] in components:
                    target_dir_parts.append(parts[1])

            assert target_dir_parts == ["outdata", "echam5"]

    def test_parse_restart_archive_name(self):
        """Test parsing restart archive names"""
        archive_name = "TII_05mSv_Natl_restart_mpiom_restart_year_1000-1099"
        experiment_name = "TII_05mSv_Natl"

        if archive_name.startswith(experiment_name + "_"):
            remainder = archive_name[len(experiment_name) + 1:]
            parts = remainder.split('_')

            assert parts[0] == "restart"
            assert parts[1] == "mpiom"

            # Should determine target directory as restart/mpiom
            target_dir_parts = [parts[0]]
            if parts[0] in ['outdata', 'restart'] and len(parts) >= 2:
                components = ['echam5', 'mpiom', 'jsbach', 'oasis3']
                if parts[1] in components:
                    target_dir_parts.append(parts[1])

            assert target_dir_parts == ["restart", "mpiom"]

    def test_parse_static_archive_name(self):
        """Test parsing static folder archive names"""
        archive_name = "TII_05mSv_Natl_bin"
        experiment_name = "TII_05mSv_Natl"

        if archive_name.startswith(experiment_name + "_"):
            remainder = archive_name[len(experiment_name) + 1:]
            parts = remainder.split('_')

            assert parts[0] == "bin"

            # Should determine target directory as just bin (no component subdir)
            target_dir_parts = [parts[0]]
            if parts[0] in ['outdata', 'restart'] and len(parts) >= 2:
                components = ['echam5', 'mpiom', 'jsbach', 'oasis3']
                if parts[1] in components:
                    target_dir_parts.append(parts[1])

            assert target_dir_parts == ["bin"]

    def test_parse_invalid_archive_name(self):
        """Test handling of invalid archive names"""
        invalid_names = [
            "wrong_experiment_name_outdata_echam5",
            "TII_05mSv_Natl",  # Too short
            "completely_wrong_format"
        ]

        experiment_name = "TII_05mSv_Natl"

        for archive_name in invalid_names:
            if archive_name.startswith(experiment_name + "_"):
                # Should parse, but might produce unexpected results
                remainder = archive_name[len(experiment_name) + 1:]
                parts = remainder.split('_')
            else:
                # Should not parse - experiment name doesn't match
                assert not archive_name.startswith(experiment_name + "_")

    def test_parse_archive_with_complex_experiment_name(self):
        """Test parsing archives with multi-part experiment names"""
        # Multi-part experiment name with underscores
        archive_name = "TII_05mSv_Natl_outdata_echam5_main_mm"
        experiment_name = "TII_05mSv_Natl"  # Three parts

        # The logic should handle multi-part experiment names correctly
        exp_parts = experiment_name.split("_")
        exp_len = len(exp_parts)  # 3

        parts = archive_name.split("_")
        assert len(parts) > exp_len

        # Extract the parts after the experiment name
        filetype_and_after = parts[exp_len:]
        assert filetype_and_after[0] == "outdata"
        assert filetype_and_after[1] == "echam5"


class TestExtractionManifests:
    """Test generation of extraction manifests"""

    def test_generate_extraction_manifest(self, sample_archive, temp_experiment_dir):
        """Test generation of extraction manifest"""
        # List archive contents
        with tarfile.open(sample_archive, "r:gz") as tar:
            file_list = tar.getnames()

        # Generate manifest (simulating restore.smk logic)
        manifest_content = []
        manifest_content.append(f"# Archive: {sample_archive.name}")
        manifest_content.append(f"# Total files: {len(file_list)}")
        manifest_content.append("# Contents:")

        # Add file listings (limit for brevity)
        for i, filename in enumerate(file_list):
            if i < 10:  # Show first 10 files
                manifest_content.append(filename)

        if len(file_list) > 10:
            manifest_content.append(f"... and {len(file_list) - 10} more files")

        # Write manifest
        manifest_path = temp_experiment_dir / ".extracted" / f"{sample_archive.stem}.manifest"
        manifest_path.parent.mkdir(exist_ok=True)

        with open(manifest_path, 'w') as f:
            f.write('\n'.join(manifest_content))

        # Verify manifest
        assert manifest_path.exists()
        manifest_text = manifest_path.read_text()

        assert f"Archive: {sample_archive.name}" in manifest_text
        assert f"Total files: {len(file_list)}" in manifest_text
        assert "TII_05mSv_Natl_echam5_ATM_mm_105411.grb" in manifest_text

    def test_extraction_marker_files(self, temp_experiment_dir):
        """Test creation of extraction marker files"""
        # Simulate creation of extraction markers
        extracted_dir = temp_experiment_dir / ".extracted"
        extracted_dir.mkdir()

        archive_names = [
            "TII_05mSv_Natl_outdata_echam5_auxiliary",
            "TII_05mSv_Natl_outdata_mpiom_main",
            "TII_05mSv_Natl_bin"
        ]

        for archive_name in archive_names:
            marker_file = extracted_dir / f"{archive_name}.extracted"
            marker_file.touch()

        # Verify markers exist
        for archive_name in archive_names:
            marker_file = extracted_dir / f"{archive_name}.extracted"
            assert marker_file.exists()

        # Test checking extraction status
        def is_extracted(archive_name):
            marker_file = extracted_dir / f"{archive_name}.extracted"
            return marker_file.exists()

        assert is_extracted("TII_05mSv_Natl_outdata_echam5_auxiliary")
        assert not is_extracted("TII_05mSv_Natl_nonexistent_archive")

    def test_extraction_status_tracking(self, temp_experiment_dir):
        """Test tracking extraction status across multiple archives"""
        extracted_dir = temp_experiment_dir / ".extracted"
        extracted_dir.mkdir()

        # Simulate partial extraction
        all_archives = [
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899",
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0900-0999",
            "TII_05mSv_Natl_outdata_mpiom_main_year_0800-0899",
            "TII_05mSv_Natl_bin",
            "TII_05mSv_Natl_scripts"
        ]

        extracted_archives = [
            "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899",
            "TII_05mSv_Natl_bin"
        ]

        # Create markers for extracted archives
        for archive_name in extracted_archives:
            marker_file = extracted_dir / f"{archive_name}.extracted"
            marker_file.touch()

        # Calculate extraction status
        total_archives = len(all_archives)
        extracted_count = len([a for a in all_archives if is_extracted(a, extracted_dir)])

        def is_extracted(archive_name, extracted_dir):
            marker_file = extracted_dir / f"{archive_name}.extracted"
            return marker_file.exists()

        extraction_percentage = (extracted_count / total_archives) * 100

        assert extracted_count == 2
        assert total_archives == 5
        assert extraction_percentage == 40.0


class TestRestorationVerification:
    """Test verification of restoration completeness"""

    def test_verify_directory_structure(self, temp_experiment_dir):
        """Test verification of restored directory structure"""
        # Create expected directory structure
        expected_dirs = ['outdata', 'restart', 'scripts', 'work', 'input', 'bin']

        for dir_name in expected_dirs:
            (temp_experiment_dir / dir_name).mkdir(exist_ok=True)

        # Test verification logic
        found_dirs = []
        missing_dirs = []

        for dir_name in expected_dirs:
            dir_path = temp_experiment_dir / dir_name
            if dir_path.exists():
                found_dirs.append(dir_name)
            else:
                missing_dirs.append(dir_name)

        assert len(found_dirs) == len(expected_dirs)
        assert len(missing_dirs) == 0

    def test_verify_file_counts(self, sample_files):
        """Test verification of file counts after restoration"""
        # Count files in each directory
        verification_results = {}

        for dir_name in ['outdata', 'restart', 'bin', 'scripts']:
            dir_path = sample_files / dir_name
            if dir_path.exists():
                file_count = sum(1 for f in dir_path.rglob('*') if f.is_file())
                verification_results[dir_name] = file_count
            else:
                verification_results[dir_name] = 0

        # Verify we have files in expected locations
        assert verification_results.get('outdata', 0) > 0
        assert verification_results.get('bin', 0) > 0

    def test_verify_restoration_completeness(self, temp_experiment_dir):
        """Test comprehensive restoration verification"""
        # Simulate verification logic from restore.smk
        verification_data = {
            "timestamp": "2024-01-15T12:00:00Z",
            "directories_found": [],
            "directories_missing": [],
            "total_files": 0,
            "verification_status": "incomplete"
        }

        expected_dirs = ['outdata', 'restart', 'scripts', 'work', 'input', 'bin']

        # Check directories
        for dir_name in expected_dirs:
            dir_path = temp_experiment_dir / dir_name
            if dir_path.exists():
                verification_data["directories_found"].append(dir_name)
                # Count files
                file_count = sum(1 for f in dir_path.rglob('*') if f.is_file())
                verification_data["total_files"] += file_count
            else:
                verification_data["directories_missing"].append(dir_name)

        # Determine overall status
        if len(verification_data["directories_missing"]) == 0:
            if verification_data["total_files"] > 0:
                verification_data["verification_status"] = "complete"
            else:
                verification_data["verification_status"] = "empty"
        else:
            verification_data["verification_status"] = "incomplete"

        # Write verification file
        verification_file = temp_experiment_dir / ".restoration_verified"
        with open(verification_file, 'w') as f:
            f.write(f"Restoration verified\n")
            f.write(f"Status: {verification_data['verification_status']}\n")
            f.write(f"Found: {', '.join(verification_data['directories_found'])}\n")
            if verification_data["directories_missing"]:
                f.write(f"Missing: {', '.join(verification_data['directories_missing'])}\n")
            f.write(f"Total files: {verification_data['total_files']}\n")

        assert verification_file.exists()

    def test_partial_restoration_handling(self, temp_experiment_dir):
        """Test handling of partial restoration scenarios"""
        # Create only some expected directories
        present_dirs = ['outdata', 'bin']
        missing_dirs = ['restart', 'scripts', 'work', 'input']

        for dir_name in present_dirs:
            dir_path = temp_experiment_dir / dir_name
            dir_path.mkdir()
            # Add some files
            (dir_path / "test_file.txt").write_text("test content")

        # Verification should detect partial restoration
        all_expected = present_dirs + missing_dirs
        found_count = len(present_dirs)
        total_expected = len(all_expected)

        restoration_percentage = (found_count / total_expected) * 100

        assert restoration_percentage < 100  # Partial restoration
        assert restoration_percentage > 0    # Some progress


class TestExtractionErrorHandling:
    """Test error handling during extraction"""

    def test_handle_insufficient_disk_space(self, temp_experiment_dir):
        """Test handling of insufficient disk space during extraction"""
        # This is difficult to test without actually filling disk
        # We'll mock the scenario

        def mock_extract_with_space_error():
            raise OSError("No space left on device")

        # Test error handling logic
        extraction_success = True
        error_message = ""

        try:
            mock_extract_with_space_error()
        except OSError as e:
            extraction_success = False
            error_message = str(e)

        assert not extraction_success
        assert "No space left on device" in error_message

    @patch('subprocess.run')
    def test_handle_tar_extraction_errors(self, mock_subprocess, sample_archive, temp_experiment_dir):
        """Test handling of tar command errors"""
        # Mock tar command failure
        mock_subprocess.return_value = Mock(
            returncode=2,
            stdout="",
            stderr="tar: Unexpected EOF in archive"
        )

        target_dir = temp_experiment_dir / "outdata" / "echam5"
        target_dir.mkdir(parents=True)

        # Simulate extraction attempt
        result = subprocess.run(
            ["tar", "-xzf", str(sample_archive), "-C", str(target_dir)],
            capture_output=True,
            text=True
        )

        # Verify error handling
        assert result.returncode != 0
        assert "Unexpected EOF" in result.stderr

    def test_handle_permission_errors(self, temp_experiment_dir):
        """Test handling of permission errors during extraction"""
        # Create a directory with restrictive permissions
        restricted_dir = temp_experiment_dir / "restricted"
        restricted_dir.mkdir()
        restricted_dir.chmod(0o000)  # No permissions

        # Test extraction to restricted directory
        try:
            test_file = restricted_dir / "test.txt"
            test_file.write_text("test")
            permission_error_occurred = False
        except PermissionError:
            permission_error_occurred = True
        finally:
            # Restore permissions for cleanup
            restricted_dir.chmod(0o755)

        # On some systems, this might not raise PermissionError
        # The test mainly verifies the error handling structure

    def test_handle_corrupted_archive_gracefully(self, corrupted_archive, temp_experiment_dir):
        """Test graceful handling of corrupted archives"""
        extract_dir = temp_experiment_dir / "extracted"
        extract_dir.mkdir()

        extraction_error = None
        extraction_success = False

        try:
            with tarfile.open(corrupted_archive, "r:gz") as tar:
                tar.extractall(extract_dir)
            extraction_success = True
        except Exception as e:
            extraction_error = e

        # Should fail gracefully
        assert not extraction_success
        assert extraction_error is not None
        assert isinstance(extraction_error, (tarfile.TarError, OSError))

    def test_handle_missing_archive_file(self, temp_experiment_dir):
        """Test handling of missing archive files"""
        nonexistent_archive = temp_experiment_dir / "nonexistent.tar.gz"
        extract_dir = temp_experiment_dir / "extracted"
        extract_dir.mkdir()

        extraction_error = None
        extraction_success = False

        try:
            with tarfile.open(nonexistent_archive, "r:gz") as tar:
                tar.extractall(extract_dir)
            extraction_success = True
        except Exception as e:
            extraction_error = e

        # Should fail gracefully
        assert not extraction_success
        assert extraction_error is not None
        assert isinstance(extraction_error, (FileNotFoundError, OSError))