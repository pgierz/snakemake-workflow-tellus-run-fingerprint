"""
Error fingerprinting system for workflow monitoring.

This module provides abstract base classes and implementations for detecting,
classifying, and reporting errors in workflow execution by scanning log files,
stderr outputs, and other monitored files.

Architecture:
    - Strategy Pattern: Different error scanners for different file types
    - Factory Pattern: ErrorScannerRegistry for instantiation
    - Composite Pattern: Aggregate multiple error patterns
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from pathlib import Path
from typing import Dict, List, Optional, Pattern, Set, Any
import re
import logging


logger = logging.getLogger(__name__)


# ============================================================================
# Error Classification
# ============================================================================


class ErrorSeverity(Enum):
    """Severity levels for detected errors."""
    DEBUG = auto()
    INFO = auto()
    WARNING = auto()
    ERROR = auto()
    CRITICAL = auto()
    FATAL = auto()


class ErrorCategory(Enum):
    """Categories of errors that can be detected."""
    # System errors
    OUT_OF_MEMORY = "out_of_memory"
    OUT_OF_DISK_SPACE = "out_of_disk_space"
    TIMEOUT = "timeout"
    PERMISSION_DENIED = "permission_denied"

    # Workflow errors
    JOB_FAILED = "job_failed"
    DEPENDENCY_MISSING = "dependency_missing"
    CONFIGURATION_ERROR = "configuration_error"

    # Model errors
    MODEL_CRASH = "model_crash"
    NUMERICAL_INSTABILITY = "numerical_instability"
    CONVERGENCE_FAILURE = "convergence_failure"
    CFL_VIOLATION = "cfl_violation"

    # Data errors
    FILE_NOT_FOUND = "file_not_found"
    CORRUPT_FILE = "corrupt_file"
    INVALID_DATA = "invalid_data"
    MISSING_VARIABLE = "missing_variable"

    # Generic
    UNKNOWN = "unknown"
    CUSTOM = "custom"


# ============================================================================
# Error Data Structures
# ============================================================================


@dataclass
class ErrorMatch:
    """
    Represents a single detected error instance.

    This captures the location, context, and classification of an error
    found in a monitored file.
    """
    # Location
    file_path: Path
    line_number: Optional[int] = None
    timestamp: Optional[datetime] = None

    # Classification
    severity: ErrorSeverity = ErrorSeverity.ERROR
    category: ErrorCategory = ErrorCategory.UNKNOWN

    # Content
    matched_pattern: Optional[str] = None
    error_message: str = ""
    context_before: List[str] = field(default_factory=list)
    context_after: List[str] = field(default_factory=list)

    # Metadata
    component: Optional[str] = None  # Which model component (echam6, fesom, etc.)
    phase: Optional[str] = None  # Which workflow phase
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """
        Serialize to dictionary.

        Returns
        -------
        Dict[str, Any]
            Dictionary representation of the ErrorMatch
        """
        return {
            "file_path": str(self.file_path),
            "line_number": self.line_number,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "severity": self.severity.name,
            "category": self.category.value,
            "matched_pattern": self.matched_pattern,
            "error_message": self.error_message,
            "context_before": self.context_before,
            "context_after": self.context_after,
            "component": self.component,
            "phase": self.phase,
            "metadata": self.metadata,
        }

    def __str__(self) -> str:
        """
        Human-readable string representation.

        Returns
        -------
        str
            Formatted error message string
        """
        loc = f"{self.file_path}"
        if self.line_number:
            loc += f":{self.line_number}"
        return f"[{self.severity.name}] {self.category.value} at {loc}: {self.error_message}"


@dataclass
class ErrorPattern:
    """
    Defines a pattern to match against file content.

    Can use regex patterns, exact strings, or custom matching logic.
    """
    pattern: str  # Regex pattern or exact string
    severity: ErrorSeverity
    category: ErrorCategory
    description: str = ""
    context_lines: int = 2  # Lines before/after to capture
    is_regex: bool = True
    case_sensitive: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """
        Compile regex pattern if needed.

        Called automatically after __init__ by dataclass.
        """
        if self.is_regex:
            flags = 0 if self.case_sensitive else re.IGNORECASE
            self._compiled_pattern = re.compile(self.pattern, flags)
        else:
            self._compiled_pattern = None

    def matches(self, line: str) -> bool:
        """
        Check if line matches this pattern.

        Parameters
        ----------
        line : str
            Line of text to check

        Returns
        -------
        bool
            True if line matches the pattern
        """
        if self.is_regex:
            return bool(self._compiled_pattern.search(line))
        else:
            if self.case_sensitive:
                return self.pattern in line
            else:
                return self.pattern.lower() in line.lower()


# ============================================================================
# Abstract Error Scanner
# ============================================================================


class ErrorScanner(ABC):
    """
    Abstract base class for error detection in files.

    Implementations scan specific file types (log files, stderr, model output)
    and detect errors based on patterns, heuristics, or structured parsing.
    """

    def __init__(
        self,
        patterns: Optional[List[ErrorPattern]] = None,
        max_file_size_mb: float = 100.0,
        encoding: str = "utf-8",
        errors: str = "replace"
    ) -> None:
        """
        Initialize error scanner.

        Parameters
        ----------
        patterns : Optional[List[ErrorPattern]], optional
            List of error patterns to match
        max_file_size_mb : float, optional
            Maximum file size to scan (safety limit), default is 100.0
        encoding : str, optional
            File encoding, default is 'utf-8'
        errors : str, optional
            How to handle encoding errors, default is 'replace'
        """
        self.patterns = patterns or []
        self.max_file_size_bytes = int(max_file_size_mb * 1024 * 1024)
        self.encoding = encoding
        self.errors = errors

    @abstractmethod
    def can_scan(self, file_path: Path) -> bool:
        """
        Check if this scanner can handle the given file.

        Parameters
        ----------
        file_path : Path
            Path to file

        Returns
        -------
        bool
            True if this scanner can process the file
        """
        pass

    @abstractmethod
    def get_default_patterns(self) -> List[ErrorPattern]:
        """
        Get default error patterns for this scanner type.

        Returns
        -------
        List[ErrorPattern]
            List of ErrorPattern objects
        """
        pass

    def scan_file(
        self,
        file_path: Path,
        component: Optional[str] = None,
        phase: Optional[str] = None
    ) -> List[ErrorMatch]:
        """
        Scan a file for errors.

        Parameters
        ----------
        file_path : Path
            Path to file to scan
        component : Optional[str], optional
            Optional component name
        phase : Optional[str], optional
            Optional workflow phase

        Returns
        -------
        List[ErrorMatch]
            List of detected ErrorMatch objects
        """
        if not self.can_scan(file_path):
            logger.debug(f"Scanner {self.__class__.__name__} cannot scan {file_path}")
            return []

        if not file_path.exists():
            logger.warning(f"File not found: {file_path}")
            return []

        # Safety check for large files
        file_size = file_path.stat().st_size
        if file_size > self.max_file_size_bytes:
            logger.warning(
                f"File {file_path} ({file_size} bytes) exceeds max size "
                f"({self.max_file_size_bytes} bytes), skipping"
            )
            return []

        try:
            return self._scan_file_impl(file_path, component, phase)
        except Exception as e:
            logger.exception(f"Error scanning file {file_path}: {e}")
            return []

    @abstractmethod
    def _scan_file_impl(
        self,
        file_path: Path,
        component: Optional[str],
        phase: Optional[str]
    ) -> List[ErrorMatch]:
        """
        Implementation of file scanning logic.

        Parameters
        ----------
        file_path : Path
            Path to file
        component : Optional[str]
            Optional component name
        phase : Optional[str]
            Optional workflow phase

        Returns
        -------
        List[ErrorMatch]
            List of ErrorMatch objects
        """
        pass

    def _match_patterns_in_lines(
        self,
        file_path: Path,
        lines: List[str],
        component: Optional[str] = None,
        phase: Optional[str] = None
    ) -> List[ErrorMatch]:
        """
        Helper method to match patterns against lines of text.

        Parameters
        ----------
        file_path : Path
            Path to source file
        lines : List[str]
            Lines of text to scan
        component : Optional[str], optional
            Optional component name
        phase : Optional[str], optional
            Optional workflow phase

        Returns
        -------
        List[ErrorMatch]
            List of ErrorMatch objects
        """
        errors = []
        patterns_to_check = self.patterns or self.get_default_patterns()

        for line_num, line in enumerate(lines, 1):
            for pattern in patterns_to_check:
                if pattern.matches(line):
                    # Extract context
                    context_start = max(0, line_num - pattern.context_lines - 1)
                    context_end = min(len(lines), line_num + pattern.context_lines)

                    error = ErrorMatch(
                        file_path=file_path,
                        line_number=line_num,
                        severity=pattern.severity,
                        category=pattern.category,
                        matched_pattern=pattern.pattern,
                        error_message=line.strip(),
                        context_before=lines[context_start:line_num-1],
                        context_after=lines[line_num:context_end],
                        component=component,
                        phase=phase,
                        metadata=pattern.metadata.copy()
                    )
                    errors.append(error)
                    logger.debug(f"Detected error: {error}")

        return errors


# ============================================================================
# Concrete Scanner Implementations
# ============================================================================


class LogFileErrorScanner(ErrorScanner):
    """
    Scanner for generic log files.

    Detects common error patterns in log files with .log, .out, .err extensions.
    """

    def can_scan(self, file_path: Path) -> bool:
        """
        Check if file is a log file.

        Parameters
        ----------
        file_path : Path
            Path to file

        Returns
        -------
        bool
            True if file is a log file
        """
        return file_path.suffix in {".log", ".out", ".err"} or "log" in file_path.name.lower()

    def get_default_patterns(self) -> List[ErrorPattern]:
        """
        Get default log file error patterns.

        Returns
        -------
        List[ErrorPattern]
            List of common log file error patterns
        """
        return [
            # Generic errors
            ErrorPattern(
                pattern=r"\b(ERROR|Error|error)\b",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.UNKNOWN,
                description="Generic error keyword"
            ),
            ErrorPattern(
                pattern=r"\b(FATAL|Fatal|fatal)\b",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.UNKNOWN,
                description="Fatal error keyword"
            ),
            ErrorPattern(
                pattern=r"\b(CRITICAL|Critical)\b",
                severity=ErrorSeverity.CRITICAL,
                category=ErrorCategory.UNKNOWN,
                description="Critical error keyword"
            ),
            ErrorPattern(
                pattern=r"\b(WARNING|Warning|warning)\b",
                severity=ErrorSeverity.WARNING,
                category=ErrorCategory.UNKNOWN,
                description="Warning keyword"
            ),

            # Memory errors
            ErrorPattern(
                pattern=r"(out of memory|OOM|memory allocation failed|cannot allocate memory)",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.OUT_OF_MEMORY,
                description="Out of memory error"
            ),

            # Disk errors
            ErrorPattern(
                pattern=r"(no space left|disk full|quota exceeded)",
                severity=ErrorSeverity.CRITICAL,
                category=ErrorCategory.OUT_OF_DISK_SPACE,
                description="Disk space error"
            ),

            # Permission errors
            ErrorPattern(
                pattern=r"(permission denied|access denied|not permitted)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.PERMISSION_DENIED,
                description="Permission error"
            ),

            # File errors
            ErrorPattern(
                pattern=r"(no such file|file not found|cannot open)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.FILE_NOT_FOUND,
                description="File not found error"
            ),

            # Timeout
            ErrorPattern(
                pattern=r"(timeout|timed out|time limit exceeded)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.TIMEOUT,
                description="Timeout error"
            ),
        ]

    def _scan_file_impl(
        self,
        file_path: Path,
        component: Optional[str],
        phase: Optional[str]
    ) -> List[ErrorMatch]:
        """Scan log file for errors."""
        try:
            with open(file_path, 'r', encoding=self.encoding, errors=self.errors) as f:
                lines = f.readlines()
            return self._match_patterns_in_lines(file_path, lines, component, phase)
        except Exception as e:
            logger.error(f"Failed to read {file_path}: {e}")
            return []


class StderrErrorScanner(LogFileErrorScanner):
    """
    Scanner for stderr output files.

    Specialized scanner for standard error output files.
    """

    def can_scan(self, file_path: Path) -> bool:
        """
        Check if file is stderr output.

        Parameters
        ----------
        file_path : Path
            Path to file

        Returns
        -------
        bool
            True if file is stderr output
        """
        name_lower = file_path.name.lower()
        return (
            "stderr" in name_lower or
            "err" in name_lower or
            file_path.suffix in {".err", ".error"}
        )


class ModelLogErrorScanner(ErrorScanner):
    """
    Scanner for climate model log files with model-specific patterns.

    Detects errors in ECHAM, FESOM, MPIOM, JSBACH, OpenIFS, and NEMO logs.
    """

    def can_scan(self, file_path: Path) -> bool:
        """
        Check if file is a model log.

        Parameters
        ----------
        file_path : Path
            Path to file

        Returns
        -------
        bool
            True if file is a climate model log
        """
        name_lower = file_path.name.lower()
        # Detect common model log patterns
        model_indicators = ["echam", "fesom", "mpiom", "jsbach", "oifs", "nemo"]
        return any(indicator in name_lower for indicator in model_indicators)

    def get_default_patterns(self) -> List[ErrorPattern]:
        """
        Get model-specific error patterns.

        Returns
        -------
        List[ErrorPattern]
            List of climate model error patterns
        """
        patterns = super().get_default_patterns() if hasattr(super(), 'get_default_patterns') else []

        # Add model-specific patterns
        patterns.extend([
            # Numerical stability
            ErrorPattern(
                pattern=r"(CFL|cfl).*(violation|exceeded|condition)",
                severity=ErrorSeverity.CRITICAL,
                category=ErrorCategory.CFL_VIOLATION,
                description="CFL condition violation"
            ),
            ErrorPattern(
                pattern=r"(numerical|numeric).*(instability|unstable)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.NUMERICAL_INSTABILITY,
                description="Numerical instability detected"
            ),
            ErrorPattern(
                pattern=r"(convergence|converge).*(fail|failed)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.CONVERGENCE_FAILURE,
                description="Convergence failure"
            ),

            # Model crashes
            ErrorPattern(
                pattern=r"(segmentation fault|segfault|SIGSEGV)",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.MODEL_CRASH,
                description="Segmentation fault"
            ),
            ErrorPattern(
                pattern=r"(floating point exception|FPE|SIGFPE)",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.MODEL_CRASH,
                description="Floating point exception"
            ),

            # Data issues
            ErrorPattern(
                pattern=r"(NaN|nan).*(detected|found|encountered)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.INVALID_DATA,
                description="NaN values detected"
            ),
            ErrorPattern(
                pattern=r"(variable|field).*(not found|missing)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.MISSING_VARIABLE,
                description="Missing variable or field"
            ),
        ])

        return patterns

    def _scan_file_impl(
        self,
        file_path: Path,
        component: Optional[str],
        phase: Optional[str]
    ) -> List[ErrorMatch]:
        """Scan model log file."""
        try:
            with open(file_path, 'r', encoding=self.encoding, errors=self.errors) as f:
                lines = f.readlines()
            return self._match_patterns_in_lines(file_path, lines, component, phase)
        except Exception as e:
            logger.error(f"Failed to read {file_path}: {e}")
            return []


# ============================================================================
# Error Scanner Registry and Factory
# ============================================================================


class ErrorScannerRegistry:
    """
    Registry for managing error scanner implementations.

    Maintains a list of error scanners and provides methods to
    register new scanners and find appropriate scanners for files.
    """

    def __init__(self) -> None:
        """
        Initialize the error scanner registry.

        Automatically registers default scanners.
        """
        self._scanners: List[ErrorScanner] = []
        self._register_default_scanners()

    def _register_default_scanners(self) -> None:
        """
        Register default scanner implementations.
        """
        self.register(ModelLogErrorScanner())
        self.register(StderrErrorScanner())
        self.register(LogFileErrorScanner())  # Fallback, check last

    def register(self, scanner: ErrorScanner) -> None:
        """
        Register a new error scanner.

        Parameters
        ----------
        scanner : ErrorScanner
            Error scanner instance to register
        """
        self._scanners.append(scanner)
        logger.debug(f"Registered error scanner: {scanner.__class__.__name__}")

    def get_scanner(self, file_path: Path) -> Optional[ErrorScanner]:
        """
        Get appropriate scanner for a file.

        Parameters
        ----------
        file_path : Path
            Path to file

        Returns
        -------
        Optional[ErrorScanner]
            First scanner that can handle the file, or None
        """
        for scanner in self._scanners:
            if scanner.can_scan(file_path):
                return scanner
        return None

    def scan_file(
        self,
        file_path: Path,
        component: Optional[str] = None,
        phase: Optional[str] = None
    ) -> List[ErrorMatch]:
        """
        Scan a file using appropriate scanner.

        Parameters
        ----------
        file_path : Path
            Path to file
        component : Optional[str], optional
            Optional component name
        phase : Optional[str], optional
            Optional workflow phase

        Returns
        -------
        List[ErrorMatch]
            List of detected errors
        """
        scanner = self.get_scanner(file_path)
        if scanner:
            logger.debug(f"Scanning {file_path} with {scanner.__class__.__name__}")
            return scanner.scan_file(file_path, component, phase)
        else:
            logger.debug(f"No scanner found for {file_path}")
            return []


# ============================================================================
# Convenience Functions
# ============================================================================


# Global scanner registry
_global_registry = ErrorScannerRegistry()


def scan_for_errors(
    file_path: Path,
    component: Optional[str] = None,
    phase: Optional[str] = None
) -> List[ErrorMatch]:
    """
    Scan a file for errors using the global scanner registry.

    Parameters
    ----------
    file_path : Path
        Path to file to scan
    component : Optional[str], optional
        Optional component name
    phase : Optional[str], optional
        Optional workflow phase

    Returns
    -------
    List[ErrorMatch]
        List of detected ErrorMatch objects
    """
    return _global_registry.scan_file(file_path, component, phase)


def register_custom_scanner(scanner: ErrorScanner) -> None:
    """
    Register a custom error scanner with the global registry.

    Parameters
    ----------
    scanner : ErrorScanner
        ErrorScanner instance to register
    """
    _global_registry.register(scanner)
