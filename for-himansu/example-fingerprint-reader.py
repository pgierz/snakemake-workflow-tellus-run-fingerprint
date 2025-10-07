#!/usr/bin/env python3
"""
Example fingerprint reader for error detection.

This module demonstrates how to read and scan error fingerprints
from configuration files to detect errors in log files.
"""
import json
import re
import pathlib
from typing import List, Optional, Pattern, Tuple

class ErrorFingerprint:
    """
    Error fingerprint scanner for detecting errors in log files.

    Parameters
    ----------
    files : List[str]
        List of file patterns to scan
    error_regex : str or Pattern
        Regular expression pattern to match errors
    error_meaning : str
        Description of what the error means
    base_folder : str, optional
        Base folder for file search, default is current directory
    context_lines : int, optional
        Number of context lines to capture before/after match, default is 1
    """

    def __init__(self, files: List[str], error_regex: str, error_meaning: str, base_folder: str = ".", context_lines: int = 1) -> None:
        self.file_patterns = files
        self.base_folder = pathlib.Path(base_folder)
        self.files = self._find_files()
        self.error_regex = error_regex if isinstance(error_regex, re.Pattern) else re.compile(error_regex)
        self.error_meaning = error_meaning
        self.context_lines = context_lines
        self.found = False
        self.found_in_file = None
        self.found_line_number = None
        self.found_line = None
        self.context_before = []
        self.context_after = []

    def _find_files(self) -> List[pathlib.Path]:
        """
        Find all files matching the patterns within base_folder.

        Returns
        -------
        List[pathlib.Path]
            List of matching file paths
        """
        found_files = []
        for pattern in self.file_patterns:
            # Use rglob to recursively search for files
            matches = list(self.base_folder.rglob(pattern))
            found_files.extend(matches)
        return found_files

    def scan(self) -> None:
        """
        Scan all files for error pattern matches.

        Updates instance attributes with match information when found.
        """
        for file in self.files:
            if not file.exists():
                continue
            try:
                with open(file) as f:
                    lines = f.readlines()
                    for line_num, line in enumerate(lines, 1):
                        if self.error_regex.search(line):
                            self.found = True
                            self.found_in_file = file
                            self.found_line_number = line_num
                            self.found_line = line.rstrip('\n')

                            # Capture context lines before
                            start_idx = max(0, line_num - 1 - self.context_lines)
                            self.context_before = [
                                lines[i].rstrip('\n')
                                for i in range(start_idx, line_num - 1)
                            ]

                            # Capture context lines after
                            end_idx = min(len(lines), line_num + self.context_lines)
                            self.context_after = [
                                lines[i].rstrip('\n')
                                for i in range(line_num, end_idx)
                            ]
                            return
            except Exception as e:
                print(f"Warning: Could not read {file}: {e}")

    def report_errors(self) -> None:
        """
        Print detailed error report if an error was found.

        Includes file location, line number, and context.
        """
        if self.found:
            print(f"\n{self.error_meaning}")
            print(f"  File: {self.found_in_file}")
            print(f"  Line: {self.found_line_number}")
            print(f"\n  Context:")

            # Print context before
            for i, ctx_line in enumerate(self.context_before):
                line_no = self.found_line_number - len(self.context_before) + i
                print(f"    {line_no:6d} | {ctx_line}")

            # Print the actual error line (highlighted)
            print(f"  > {self.found_line_number:6d} | {self.found_line}")

            # Print context after
            for i, ctx_line in enumerate(self.context_after):
                line_no = self.found_line_number + i + 1
                print(f"    {line_no:6d} | {ctx_line}")

    def to_table_row(self) -> Tuple[str, str, str, str]:
        """
        Return data as a tuple for table display.

        Returns
        -------
        Tuple[str, str, str, str]
            Tuple of (file_path, line_number, pattern, meaning)
        """
        return (
            str(self.found_in_file) if self.found_in_file else "N/A",
            str(self.found_line_number) if self.found_line_number else "N/A",
            self.error_regex.pattern,
            self.error_meaning
        )

    @classmethod
    def from_dict(cls, d: dict, base_folder: str = ".", context_lines: int = 1) -> 'ErrorFingerprint':
        """
        Create ErrorFingerprint from dictionary.

        Parameters
        ----------
        d : dict
            Dictionary with 'files', 'error_regex', 'error_meaning' keys
        base_folder : str, optional
            Base folder for file search
        context_lines : int, optional
            Number of context lines

        Returns
        -------
        ErrorFingerprint
            New ErrorFingerprint instance
        """
        return cls(
            d['files'],
            d['error_regex'],
            d['error_meaning'],
            base_folder,
            d.get('context_lines', context_lines)
        )

    def __repr__(self) -> str:
        """
        Return string representation of ErrorFingerprint.

        Returns
        -------
        str
            String representation
        """
        return f"ErrorFingerprint(files={self.files}, error_regex={self.error_regex}, error_meaning={self.error_meaning})"
        


def print_table(errors_found: List[ErrorFingerprint]) -> None:
    """
    Print errors in a formatted table.

    Parameters
    ----------
    errors_found : List[ErrorFingerprint]
        List of ErrorFingerprint instances with found errors
    """
    if not errors_found:
        return

    headers = ("File", "Line", "Pattern", "Meaning")
    rows = [ef.to_table_row() for ef in errors_found]

    # Calculate column widths
    col_widths = [
        max(len(str(headers[i])), max(len(str(row[i])) for row in rows))
        for i in range(len(headers))
    ]

    # Create separator
    separator = "+-" + "-+-".join("-" * w for w in col_widths) + "-+"

    # Print table
    print(separator)
    header_row = "| " + " | ".join(str(headers[i]).ljust(col_widths[i]) for i in range(len(headers))) + " |"
    print(header_row)
    print(separator)

    for row in rows:
        data_row = "| " + " | ".join(str(row[i]).ljust(col_widths[i]) for i in range(len(row))) + " |"
        print(data_row)

    print(separator)


if __name__ == "__main__":
    with open('example-fingerprint.json') as f:
        fingerprints = json.load(f)

    base_folder = fingerprints.get('base_folder', '.')
    default_context_lines = fingerprints.get('context_lines', 1)
    print(f"{'='*70}")
    print(f"Error Fingerprint Scanner")
    print(f"{'='*70}")
    print(f"Base folder: {pathlib.Path(base_folder).resolve()}")
    print(f"Total fingerprints: {len(fingerprints['error_fingerprints'])}")
    print(f"Default context lines: {default_context_lines}")
    print()

    # Collect all error fingerprints
    error_fingerprints = []
    all_files = set()

    for idx, error_fingerprint in enumerate(fingerprints['error_fingerprints'], 1):
        ef = ErrorFingerprint.from_dict(error_fingerprint, base_folder, default_context_lines)
        error_fingerprints.append(ef)
        all_files.update(ef.files)
        print(f"Fingerprint {idx}:")
        print(f"  Pattern: {ef.error_regex.pattern}")
        print(f"  Context lines: {ef.context_lines}")
        print(f"  Files to scan: {', '.join(str(f) for f in ef.files) if ef.files else 'None found'}")
        print(f"  Meaning: {ef.error_meaning}")
        print()

    print(f"{'-'*70}")
    print(f"Unique files to scan: {len(all_files)}")
    if all_files:
        for f in sorted(all_files):
            size = f.stat().st_size if f.exists() else 0
            size_mb = size / (1024 * 1024)
            print(f"  • {f} ({size_mb:.2f} MB)")
    print(f"{'-'*70}")
    print()

    # Perform scanning
    print("Scanning files...")
    errors_found = []
    for ef in error_fingerprints:
        ef.scan()
        if ef.found:
            errors_found.append(ef)

    print()
    if errors_found:
        print(f"{'='*70}")
        print(f"⚠ {len(errors_found)} Error(s) Detected")
        print(f"{'='*70}")
        print()
        print_table(errors_found)

        print(f"\n{'='*70}")
        print("Detailed Error Reports")
        print(f"{'='*70}")
        for ef in errors_found:
            ef.report_errors()
    else:
        print(f"{'='*70}")
        print(f"✓ No errors found")
        print(f"{'='*70}")
