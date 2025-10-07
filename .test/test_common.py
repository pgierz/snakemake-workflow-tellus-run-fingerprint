"""
Tests for common.smk utility functions
"""

import pytest
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import sys
import os

# Import the functions to test
sys.path.append(str(Path(__file__).parent.parent / "workflow" / "rules"))

# Mock the global variables that would be set by Snakemake
def setup_common_globals(config, root_path):
    """Helper to set up common.smk globals for testing"""
    import common

    # Mock the expanded config
    common.expanded_config = config
    common.EXPERIMENT = config["experiment"]["name"]
    common.ROOT_PATH = Path(root_path)
    common.ARCHIVE_PATH = common.ROOT_PATH / config["paths"]["archive"]
    common.HSM_DEST = config["paths"]["hsm_destination"]

    return common


class TestExpandConfigVariables:
    """Test config variable expansion"""

    def test_expand_experiment_name(self):
        from common import expand_config_variables

        config = {
            "experiment": {"name": "TII_05mSv_Natl", "type": "cosmos-aso-wiso-hosing"}
        }

        # Test string expansion
        result = expand_config_variables("{experiment.name}_test", config)
        assert result == "TII_05mSv_Natl_test"

    def test_expand_experiment_type(self):
        from common import expand_config_variables

        config = {
            "experiment": {"name": "TII_05mSv_Natl", "type": "cosmos-aso-wiso-hosing"}
        }

        result = expand_config_variables("path/{experiment.type}/{experiment.name}", config)
        assert result == "path/cosmos-aso-wiso-hosing/TII_05mSv_Natl"

    def test_expand_list(self):
        from common import expand_config_variables

        config = {
            "experiment": {"name": "TEST", "type": "TYPE"}
        }

        test_list = ["{experiment.name}_file1", "{experiment.type}_file2", "static_file"]
        result = expand_config_variables(test_list, config)

        assert result == ["TEST_file1", "TYPE_file2", "static_file"]

    def test_expand_dict(self):
        from common import expand_config_variables

        config = {
            "experiment": {"name": "TEST", "type": "TYPE"}
        }

        test_dict = {
            "name": "{experiment.name}",
            "type": "{experiment.type}",
            "static": "value"
        }
        result = expand_config_variables(test_dict, config)

        assert result == {
            "name": "TEST",
            "type": "TYPE",
            "static": "value"
        }

    def test_no_expansion_needed(self):
        from common import expand_config_variables

        config = {"experiment": {"name": "TEST"}}

        # String without variables
        assert expand_config_variables("no_variables", config) == "no_variables"

        # Non-string types
        assert expand_config_variables(123, config) == 123
        assert expand_config_variables(True, config) == True


class TestParseArchiveName:
    """Test archive name parsing"""

    def test_parse_outdata_archive(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        result = common.parse_archive_name("TII_05mSv_Natl_outdata_echam5_main_mm")
        assert result == {"filetype": "outdata", "component": "echam5"}

    def test_parse_restart_archive(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        result = common.parse_archive_name("TII_05mSv_Natl_restart_mpiom_restart")
        assert result == {"filetype": "restart", "component": "mpiom"}

    def test_parse_static_archive(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        result = common.parse_archive_name("TII_05mSv_Natl_bin")
        assert result == {"filetype": "bin", "component": "unknown"}

    def test_parse_unknown_format(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        result = common.parse_archive_name("wrong_format")
        assert result == {"component": "unknown", "filetype": "unknown"}

    def test_parse_insufficient_parts(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        result = common.parse_archive_name("TII_05mSv_Natl_only")
        assert result == {"component": "unknown", "filetype": "unknown"}


class TestExtractYearFromFilename:
    """Test year extraction from filenames"""

    def test_echam5_date_pattern(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        component_config = {
            "name": "echam5",
            "date_pattern": "_(\\d{6})\\.(grb|nc)$",
            "date_format": "%Y%m"
        }

        # Test valid ECHAM5 file
        year = common.extract_year_from_filename("TII_05mSv_Natl_echam5_main_mm_080012.nc", component_config)
        assert year == 800

    def test_mpiom_date_pattern(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        component_config = {
            "name": "mpiom",
            "date_pattern": "_(\\d{8})_\\d{8}\\.(nc|grb)$",
            "date_format": "%Y%m%d"
        }

        # Test valid MPIOM file
        year = common.extract_year_from_filename("TII_05mSv_Natl_mpiom_08000101_08001231.nc", component_config)
        assert year == 800

    def test_restart_date_pattern(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        component_config = {
            "name": "echam5",
            "date_pattern": "_(\\d{8})\\.nc$",
            "date_format": "%Y%m%d"
        }

        # Test restart file
        year = common.extract_year_from_filename("hdrestart_TII_05mSv_Natl_08000101.nc", component_config)
        assert year == 800

    def test_invalid_date_format(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        component_config = {
            "name": "echam5",
            "date_pattern": "_(\\d{6})\\.(grb|nc)$",
            "date_format": "%Y%m"
        }

        # Test invalid date
        year = common.extract_year_from_filename("TII_05mSv_Natl_echam5_main_mm_999999.nc", component_config)
        assert year is None

    def test_no_date_match(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        component_config = {
            "name": "echam5",
            "date_pattern": "_(\\d{6})\\.(grb|nc)$",
            "date_format": "%Y%m"
        }

        # Test file without date
        year = common.extract_year_from_filename("TII_05mSv_Natl_echam5_no_date.grb", component_config)
        assert year is None

    def test_legacy_patterns_echam5(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        component_config = {"name": "echam5"}

        # Test legacy ECHAM5 pattern (without explicit date_pattern)
        year = common.extract_year_from_filename("TII_05mSv_Natl_echam5_08000101.grb", component_config)
        assert year == 800

    def test_legacy_patterns_mpiom(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        component_config = {"name": "mpiom"}

        # Test legacy MPIOM pattern
        year = common.extract_year_from_filename("addmean_3d_mpiom_08000101_08001231.nc", component_config)
        assert year == 800

    def test_year_offset(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        component_config = {
            "name": "test",
            "year_pattern": "_(\\d{2})\\d{4}\\.",
            "year_offset": 800  # Add 800 to extracted year
        }

        # Test with year offset (e.g., 08 -> 808)
        year = common.extract_year_from_filename("test_file_080101.nc", component_config)
        assert year == 808


class TestFindFilesByPatterns:
    """Test file pattern matching"""

    def test_find_single_pattern(self, sample_files):
        from common import find_files_by_patterns

        base_path = sample_files / "outdata" / "echam5"
        patterns = ["TII_05mSv_Natl_echam5_main_mm_*.nc"]

        files = find_files_by_patterns(base_path, patterns)

        # Should find 2 main_mm files
        assert len(files) == 2
        assert all("main_mm" in f.name for f in files)

    def test_find_multiple_patterns(self, sample_files):
        from common import find_files_by_patterns

        base_path = sample_files / "outdata" / "echam5"
        patterns = ["TII_05mSv_Natl_echam5_main_mm_*.nc", "TII_05mSv_Natl_echam5_wiso_mm_*.nc"]

        files = find_files_by_patterns(base_path, patterns)

        # Should find both main_mm and wiso_mm files
        assert len(files) == 4  # 2 main_mm + 2 wiso_mm

    def test_find_wildcard_patterns(self, sample_files):
        from common import find_files_by_patterns

        base_path = sample_files / "outdata" / "echam5"
        patterns = ["codelist_*"]

        files = find_files_by_patterns(base_path, patterns)

        # Should find 1 codelist file
        assert len(files) == 1
        assert "codelist" in files[0].name

    def test_no_matches(self, sample_files):
        from common import find_files_by_patterns

        base_path = sample_files / "outdata" / "echam5"
        patterns = ["nonexistent_pattern_*.xyz"]

        files = find_files_by_patterns(base_path, patterns)
        assert len(files) == 0

    def test_sorted_deduplication(self, sample_files):
        from common import find_files_by_patterns

        base_path = sample_files / "outdata" / "echam5"
        # Overlapping patterns that might match the same files
        patterns = ["TII_05mSv_Natl_echam5_*.nc", "TII_05mSv_Natl_echam5_main_mm_*.nc"]

        files = find_files_by_patterns(base_path, patterns)

        # Should be sorted and deduplicated
        assert len(files) == 4  # No duplicates
        assert files == sorted(files)  # Sorted order


class TestGroupFilesByYears:
    """Test year-based file grouping"""

    def test_group_by_100_year_blocks(self, sample_files, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        files = [
            sample_files / "outdata" / "echam5" / "TII_05mSv_Natl_echam5_main_mm_080001.nc",
            sample_files / "outdata" / "echam5" / "TII_05mSv_Natl_echam5_main_mm_090001.nc"
        ]

        component_config = {
            "name": "echam5",
            "date_pattern": "_(\\d{6})\\.(grb|nc)$",
            "date_format": "%Y%m"
        }

        groups = common.group_files_by_years(files, component_config, 100)

        # Should create two 100-year blocks
        assert "0800-0899" in groups
        assert "0900-0999" in groups
        assert len(groups["0800-0899"]) == 1
        assert len(groups["0900-0999"]) == 1

    def test_group_with_no_date_files(self, sample_files, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        files = [
            sample_files / "outdata" / "echam5" / "codelist_echam5_main_mm"  # No date pattern
        ]

        component_config = {
            "name": "echam5",
            "date_pattern": "_(\\d{6})\\.(grb|nc)$",
            "date_format": "%Y%m"
        }

        groups = common.group_files_by_years(files, component_config, 100)

        # Files without dates go to 'other'
        assert "other" in groups
        assert len(groups["other"]) == 1

    def test_different_block_sizes(self, sample_files, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        files = [
            sample_files / "outdata" / "echam5" / "TII_05mSv_Natl_echam5_main_mm_080001.nc"
        ]

        component_config = {
            "name": "echam5",
            "date_pattern": "_(\\d{6})\\.(grb|nc)$",
            "date_format": "%Y%m"
        }

        # Test 50-year blocks
        groups = common.group_files_by_years(files, component_config, 50)
        assert "0800-0849" in groups

        # Test 10-year blocks
        groups = common.group_files_by_years(files, component_config, 10)
        assert "0800-0809" in groups


class TestGetComponentFiletypeArchives:
    """Test archive target generation"""

    def test_temporal_archives(self, sample_files, mock_config_with_root):
        common = setup_common_globals(mock_config_with_root, sample_files)

        # Mock the configuration for component
        filetype_config = {
            "path": "outdata/echam5",
            "block_size": 100,
            "date_pattern": "_(\\d{6})\\.(grb|nc)$",
            "date_format": "%Y%m",
            "file_patterns": {
                "main_mm": ["TII_05mSv_Natl_echam5_main_mm_*.nc"]
            }
        }

        archives = common.get_component_filetype_archives("echam5", "outdata", filetype_config)

        # Should create archives for both year ranges found (800-899, 900-999)
        assert len(archives) == 2
        assert any("year_0800-0899" in archive for archive in archives)
        assert any("year_0900-0999" in archive for archive in archives)

    def test_static_archives(self, sample_files, mock_config_with_root):
        common = setup_common_globals(mock_config_with_root, sample_files)

        filetype_config = {
            "path": "outdata/echam5",
            "block_size": 100,
            "static_patterns": {
                "auxiliary": ["codelist_*", "TII_05mSv_Natl_echam5_ATM_mm_*.grb"]
            }
        }

        archives = common.get_component_filetype_archives("echam5", "outdata", filetype_config)

        # Should create one static archive
        assert len(archives) == 1
        assert "auxiliary" in archives[0]
        assert "year" not in archives[0]  # Static archives don't have year ranges

    def test_fallback_archive(self, sample_files, mock_config_with_root):
        common = setup_common_globals(mock_config_with_root, sample_files)

        # Configuration without patterns - should fallback to archive everything
        filetype_config = {
            "path": "outdata/echam5",
            "block_size": 100
        }

        archives = common.get_component_filetype_archives("echam5", "outdata", filetype_config)

        # Should create one fallback archive
        assert len(archives) == 1
        assert archives[0].endswith("TII_05mSv_Natl_outdata_echam5")

    def test_no_files_found(self, temp_experiment_dir, mock_config_with_root):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        filetype_config = {
            "path": "outdata/echam5",  # Empty directory
            "block_size": 100,
            "file_patterns": {
                "main_mm": ["TII_05mSv_Natl_echam5_main_mm_*.nc"]
            }
        }

        archives = common.get_component_filetype_archives("echam5", "outdata", filetype_config)

        # Should return empty list when no files found
        assert len(archives) == 0


class TestGetStaticFolderArchives:
    """Test static folder archive generation"""

    def test_existing_static_folders(self, sample_files, mock_config_with_root):
        common = setup_common_globals(mock_config_with_root, sample_files)

        # Mock config with static folders
        common.config = mock_config_with_root

        archives = common.get_static_folder_archives()

        # Should find archives for each existing static folder
        expected_folders = ["bin", "scripts", "log", "work", "input"]
        assert len(archives) == len(expected_folders)

        for folder in expected_folders:
            assert any(f"TII_05mSv_Natl_{folder}" in archive for archive in archives)

    def test_nonexistent_static_folders(self, temp_experiment_dir, mock_config_with_root):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        # Remove static folders
        for folder in ["bin", "scripts", "log", "work", "input"]:
            folder_path = temp_experiment_dir / folder
            if folder_path.exists():
                folder_path.rmdir()

        common.config = mock_config_with_root
        archives = common.get_static_folder_archives()

        # Should return empty list for nonexistent folders
        assert len(archives) == 0


class TestGetFilesForArchive:
    """Test file list generation for specific archives"""

    def test_temporal_archive_files(self, sample_files, mock_config_with_root):
        common = setup_common_globals(mock_config_with_root, sample_files)

        # Update config to match test files
        common.expanded_config = mock_config_with_root

        archive_path = common.ARCHIVE_PATH / "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899.tar.gz"

        files = common.get_files_for_archive(str(archive_path))

        # Should find files in the 800-899 year range
        assert len(files) > 0
        assert all("main_mm" in f for f in files)
        assert any("080001" in f for f in files)

    def test_static_archive_files(self, sample_files, mock_config_with_root):
        common = setup_common_globals(mock_config_with_root, sample_files)

        common.expanded_config = mock_config_with_root

        archive_path = common.ARCHIVE_PATH / "TII_05mSv_Natl_outdata_echam5_auxiliary.tar.gz"

        files = common.get_files_for_archive(str(archive_path))

        # Should find auxiliary files
        assert len(files) > 0
        assert any("codelist" in f for f in files)

    def test_static_folder_archive_files(self, sample_files, mock_config_with_root):
        common = setup_common_globals(mock_config_with_root, sample_files)

        archive_path = common.ARCHIVE_PATH / "TII_05mSv_Natl_bin.tar.gz"

        files = common.get_files_for_archive(str(archive_path))

        # Should find files in bin folder
        assert len(files) > 0
        assert any("echam5" in f for f in files)

    def test_invalid_archive_name(self, sample_files, mock_config_with_root):
        common = setup_common_globals(mock_config_with_root, sample_files)

        archive_path = common.ARCHIVE_PATH / "invalid_archive_name.tar.gz"

        files = common.get_files_for_archive(str(archive_path))

        # Should return empty list for invalid names
        assert len(files) == 0


class TestScanDirectory:
    """Test directory scanning functionality"""

    def test_scan_with_files(self, sample_files):
        from common import scan_directory

        stats = scan_directory(sample_files / "outdata" / "echam5")

        assert stats["file_count"] > 0
        assert stats["size_gb"] > 0
        assert ".nc" in stats["file_types"]
        assert ".grb" in stats["file_types"]

    def test_scan_empty_directory(self, temp_experiment_dir):
        from common import scan_directory

        empty_dir = temp_experiment_dir / "empty"
        empty_dir.mkdir()

        stats = scan_directory(empty_dir)

        assert stats["file_count"] == 0
        assert stats["size_gb"] == 0
        assert len(stats["file_types"]) == 0

    def test_scan_nonexistent_directory(self):
        from common import scan_directory

        # Should handle nonexistent directories gracefully
        stats = scan_directory("/nonexistent/path")

        assert stats["file_count"] == 0
        assert stats["size_gb"] == 0


class TestGroupTargetsByComponent:
    """Test archive target grouping"""

    def test_group_outdata_archives(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        targets = [
            str(common.ARCHIVE_PATH / "TII_05mSv_Natl_outdata_echam5_main_mm_year_0800-0899"),
            str(common.ARCHIVE_PATH / "TII_05mSv_Natl_outdata_mpiom_mpiom_main_year_0800-0899"),
            str(common.ARCHIVE_PATH / "TII_05mSv_Natl_bin")
        ]

        grouped = common.group_targets_by_component(targets)

        assert "outdata_echam5" in grouped
        assert "outdata_mpiom" in grouped
        assert "static" in grouped

    def test_group_restart_archives(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        targets = [
            str(common.ARCHIVE_PATH / "TII_05mSv_Natl_restart_echam5_hdrestart_year_0800-0899"),
            str(common.ARCHIVE_PATH / "TII_05mSv_Natl_restart_mpiom_restart_year_0800-0899")
        ]

        grouped = common.group_targets_by_component(targets)

        assert "restart_echam5" in grouped
        assert "restart_mpiom" in grouped

    def test_group_unknown_archives(self, mock_config_with_root, temp_experiment_dir):
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        targets = [
            str(common.ARCHIVE_PATH / "unknown_archive_format")
        ]

        grouped = common.group_targets_by_component(targets)

        assert "other" in grouped


class TestEdgeCases:
    """Test edge cases and error conditions"""

    def test_malformed_archive_names(self, malformed_files, mock_config_with_root):
        common = setup_common_globals(mock_config_with_root, malformed_files)

        # Test with files that don't match expected patterns
        component_config = {
            "name": "echam5",
            "date_pattern": "_(\\d{6})\\.(grb|nc)$",
            "date_format": "%Y%m"
        }

        files = [
            malformed_files / "outdata" / "echam5" / "wrong_format_file.nc",
            malformed_files / "outdata" / "echam5" / "TII_05mSv_Natl_echam5_no_date.grb"
        ]

        groups = common.group_files_by_years(files, component_config, 100)

        # All malformed files should go to 'other'
        assert "other" in groups
        assert len(groups["other"]) == 2

    def test_empty_file_patterns(self, sample_files, mock_config_with_root):
        common = setup_common_globals(mock_config_with_root, sample_files)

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

    def test_large_file_handling(self, malformed_files):
        from common import scan_directory

        # Test with directory containing large binary file
        stats = scan_directory(malformed_files / "outdata" / "echam5")

        assert stats["file_count"] > 0
        assert stats["size_gb"] > 0  # Should account for the 1MB binary file

    def test_special_characters_in_paths(self, temp_experiment_dir, mock_config_with_root):
        """Test handling of paths with special characters"""
        common = setup_common_globals(mock_config_with_root, temp_experiment_dir)

        # Create directory with spaces and special characters
        special_dir = temp_experiment_dir / "test dir with spaces & chars"
        special_dir.mkdir()
        (special_dir / "test file.nc").write_text("test")

        stats = common.scan_directory(special_dir)
        assert stats["file_count"] == 1

    def test_very_long_filename(self, temp_experiment_dir):
        """Test handling of very long filenames"""
        from common import extract_year_from_filename

        # Create a very long filename
        long_name = "a" * 200 + "_080001.nc"

        component_config = {
            "name": "test",
            "date_pattern": "_(\\d{6})\\.nc$",
            "date_format": "%Y%m"
        }

        # Should still extract year correctly
        year = extract_year_from_filename(long_name, component_config)
        assert year == 800

    def test_unicode_in_filenames(self, temp_experiment_dir):
        """Test handling of unicode characters in filenames"""
        from common import extract_year_from_filename

        unicode_name = "test_üñíçødé_080001.nc"

        component_config = {
            "name": "test",
            "date_pattern": "_(\\d{6})\\.nc$",
            "date_format": "%Y%m"
        }

        year = extract_year_from_filename(unicode_name, component_config)
        assert year == 800