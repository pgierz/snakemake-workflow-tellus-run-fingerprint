"""
ESM-Tools specific error patterns and scanners.

This module provides error detection patterns specific to ESM-Tools workflows
and the climate models commonly used with it (ECHAM6, FESOM, MPIOM, JSBACH, etc.).
"""

from pathlib import Path
from typing import List, Optional
import logging

from error_fingerprints import (
    ErrorScanner,
    ErrorPattern,
    ErrorMatch,
    ErrorSeverity,
    ErrorCategory,
    register_custom_scanner
)


logger = logging.getLogger(__name__)


class EsmToolsWorkflowErrorScanner(ErrorScanner):
    """
    Scanner for ESM-Tools workflow-level errors (not model-specific).

    Detects errors in ESM-Tools workflow management logs.
    """

    def can_scan(self, file_path: Path) -> bool:
        """
        Check if file is an ESM-Tools workflow log.

        Parameters
        ----------
        file_path : Path
            Path to file

        Returns
        -------
        bool
            True if file is an ESM-Tools workflow log
        """
        name_lower = file_path.name.lower()
        return (
            "esm_tools" in name_lower or
            "esm-tools" in name_lower or
            "esm_master" in name_lower or
            "compute" in name_lower  # ESM-Tools compute logs
        )

    def get_default_patterns(self) -> List[ErrorPattern]:
        """
        Get ESM-Tools workflow error patterns.

        Returns
        -------
        List[ErrorPattern]
            List of ESM-Tools workflow error patterns
        """
        return [
            # ESM-Tools specific errors
            ErrorPattern(
                pattern=r"ESM-Tools.*ERROR",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.CONFIGURATION_ERROR,
                description="ESM-Tools configuration error"
            ),
            ErrorPattern(
                pattern=r"ERROR.*esm_runscripts",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.CONFIGURATION_ERROR,
                description="ESM runscripts error"
            ),

            # Job scheduling errors
            ErrorPattern(
                pattern=r"(sbatch|srun).*(failed|error)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.JOB_FAILED,
                description="SLURM job submission failed"
            ),
            ErrorPattern(
                pattern=r"Job.*cancelled|Job.*killed",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.JOB_FAILED,
                description="Job was cancelled or killed"
            ),

            # Missing dependencies
            ErrorPattern(
                pattern=r"(missing|not found).*(namelists|forcing|boundary|restart)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.DEPENDENCY_MISSING,
                description="Missing input files"
            ),

            # Workflow state errors
            ErrorPattern(
                pattern=r"(inconsistent|corrupt).*(state|config)",
                severity=ErrorSeverity.CRITICAL,
                category=ErrorCategory.CONFIGURATION_ERROR,
                description="Workflow state corruption"
            ),
        ]

    def _scan_file_impl(
        self,
        file_path: Path,
        component: Optional[str],
        phase: Optional[str]
    ) -> List[ErrorMatch]:
        """Scan ESM-Tools workflow log."""
        try:
            with open(file_path, 'r', encoding=self.encoding, errors=self.errors) as f:
                lines = f.readlines()
            return self._match_patterns_in_lines(file_path, lines, component, phase)
        except Exception as e:
            logger.error(f"Failed to read {file_path}: {e}")
            return []


class Echam6ErrorScanner(ErrorScanner):
    """
    Scanner for ECHAM6 atmosphere model errors.

    Detects errors specific to the ECHAM6 atmospheric model.
    """

    def can_scan(self, file_path: Path) -> bool:
        """
        Check if file is an ECHAM6 log.

        Parameters
        ----------
        file_path : Path
            Path to file

        Returns
        -------
        bool
            True if file is an ECHAM6 log
        """
        name_lower = file_path.name.lower()
        return "echam" in name_lower or "echam6" in name_lower

    def get_default_patterns(self) -> List[ErrorPattern]:
        """
        Get ECHAM6-specific error patterns.

        Returns
        -------
        List[ErrorPattern]
            List of ECHAM6 error patterns
        """
        return [
            # ECHAM6 crashes
            ErrorPattern(
                pattern=r"ECHAM.*aborted",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.MODEL_CRASH,
                description="ECHAM6 model abort"
            ),
            ErrorPattern(
                pattern=r"finish_echam",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.MODEL_CRASH,
                description="ECHAM6 abnormal termination"
            ),

            # Timestep issues
            ErrorPattern(
                pattern=r"time.*step.*too (large|small)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.CFL_VIOLATION,
                description="Timestep size issue"
            ),

            # Physics errors
            ErrorPattern(
                pattern=r"(radiation|convection|cloud).*error",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.MODEL_CRASH,
                description="Physics parameterization error"
            ),

            # Data issues
            ErrorPattern(
                pattern=r"(SST|sea surface temperature).*error",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.INVALID_DATA,
                description="SST boundary condition error"
            ),
            ErrorPattern(
                pattern=r"(ozone|aerosol|greenhouse gas).*missing",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.MISSING_VARIABLE,
                description="Missing forcing data"
            ),

            # Numerical issues
            ErrorPattern(
                pattern=r"negative.*value.*(humidity|water|precipitation)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.NUMERICAL_INSTABILITY,
                description="Negative moisture value"
            ),
            ErrorPattern(
                pattern=r"(temperature|pressure).*(extreme|unrealistic)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.NUMERICAL_INSTABILITY,
                description="Unrealistic state variables"
            ),
        ]

    def _scan_file_impl(
        self,
        file_path: Path,
        component: Optional[str],
        phase: Optional[str]
    ) -> List[ErrorMatch]:
        """Scan ECHAM6 log file."""
        try:
            with open(file_path, 'r', encoding=self.encoding, errors=self.errors) as f:
                lines = f.readlines()
            return self._match_patterns_in_lines(file_path, lines, "echam6", phase)
        except Exception as e:
            logger.error(f"Failed to read {file_path}: {e}")
            return []


class FesomErrorScanner(ErrorScanner):
    """
    Scanner for FESOM ocean model errors.

    Detects errors specific to the FESOM ocean model.
    """

    def can_scan(self, file_path: Path) -> bool:
        """
        Check if file is a FESOM log.

        Parameters
        ----------
        file_path : Path
            Path to file

        Returns
        -------
        bool
            True if file is a FESOM log
        """
        name_lower = file_path.name.lower()
        return "fesom" in name_lower

    def get_default_patterns(self) -> List[ErrorPattern]:
        """
        Get FESOM-specific error patterns.

        Returns
        -------
        List[ErrorPattern]
            List of FESOM error patterns
        """
        return [
            # FESOM crashes
            ErrorPattern(
                pattern=r"FESOM.*error|FESOM.*abort",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.MODEL_CRASH,
                description="FESOM model crash"
            ),

            # CFL violations
            ErrorPattern(
                pattern=r"CFL.*(exceeded|violation)|time.*step.*too.*large",
                severity=ErrorSeverity.CRITICAL,
                category=ErrorCategory.CFL_VIOLATION,
                description="CFL condition violation in FESOM"
            ),

            # Mesh/grid errors
            ErrorPattern(
                pattern=r"(mesh|grid).*(error|corrupt|invalid)",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.CONFIGURATION_ERROR,
                description="Mesh or grid error"
            ),

            # Numerical instabilities
            ErrorPattern(
                pattern=r"(velocity|salinity|temperature).*(diverge|unstable)",
                severity=ErrorSeverity.CRITICAL,
                category=ErrorCategory.NUMERICAL_INSTABILITY,
                description="Numerical instability in ocean variables"
            ),
            ErrorPattern(
                pattern=r"negative.*salinity",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.NUMERICAL_INSTABILITY,
                description="Negative salinity values"
            ),

            # Ice model errors
            ErrorPattern(
                pattern=r"(ice|sea.?ice).*(error|failed)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.MODEL_CRASH,
                description="Sea ice component error"
            ),
        ]

    def _scan_file_impl(
        self,
        file_path: Path,
        component: Optional[str],
        phase: Optional[str]
    ) -> List[ErrorMatch]:
        """Scan FESOM log file."""
        try:
            with open(file_path, 'r', encoding=self.encoding, errors=self.errors) as f:
                lines = f.readlines()
            return self._match_patterns_in_lines(file_path, lines, "fesom", phase)
        except Exception as e:
            logger.error(f"Failed to read {file_path}: {e}")
            return []


class OifsErrorScanner(ErrorScanner):
    """
    Scanner for OpenIFS atmosphere model errors.

    Detects errors specific to the OpenIFS atmospheric model.
    """

    def can_scan(self, file_path: Path) -> bool:
        """
        Check if file is an OpenIFS log.

        Parameters
        ----------
        file_path : Path
            Path to file

        Returns
        -------
        bool
            True if file is an OpenIFS log
        """
        name_lower = file_path.name.lower()
        return "oifs" in name_lower or "openifs" in name_lower or "ifs" in name_lower

    def get_default_patterns(self) -> List[ErrorPattern]:
        """
        Get OpenIFS-specific error patterns.

        Returns
        -------
        List[ErrorPattern]
            List of OpenIFS error patterns
        """
        return [
            # OpenIFS specific messages
            ErrorPattern(
                pattern=r"ABORT.*IFS",
                severity=ErrorSeverity.FATAL,
                category=ErrorCategory.MODEL_CRASH,
                description="OpenIFS abort"
            ),
            ErrorPattern(
                pattern=r"IFS.*ERROR",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.MODEL_CRASH,
                description="IFS error message"
            ),

            # Spectral transform errors
            ErrorPattern(
                pattern=r"(spectral|transform|spherical harmonic).*(error|failed)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.MODEL_CRASH,
                description="Spectral transform error"
            ),

            # Dynamics errors
            ErrorPattern(
                pattern=r"(dynamics|vorticity|divergence).*(unstable|error)",
                severity=ErrorSeverity.CRITICAL,
                category=ErrorCategory.NUMERICAL_INSTABILITY,
                description="Dynamics instability"
            ),

            # GRIB errors
            ErrorPattern(
                pattern=r"GRIB.*(error|failed|corrupt)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.CORRUPT_FILE,
                description="GRIB file error"
            ),
        ]

    def _scan_file_impl(
        self,
        file_path: Path,
        component: Optional[str],
        phase: Optional[str]
    ) -> List[ErrorMatch]:
        """Scan OpenIFS log file."""
        try:
            with open(file_path, 'r', encoding=self.encoding, errors=self.errors) as f:
                lines = f.readlines()
            return self._match_patterns_in_lines(file_path, lines, "oifs", phase)
        except Exception as e:
            logger.error(f"Failed to read {file_path}: {e}")
            return []


class RecomErrorScanner(ErrorScanner):
    """
    Scanner for RECOM biogeochemistry model errors.

    Detects errors specific to the RECOM biogeochemistry model.
    """

    def can_scan(self, file_path: Path) -> bool:
        """
        Check if file is a RECOM log.

        Parameters
        ----------
        file_path : Path
            Path to file

        Returns
        -------
        bool
            True if file is a RECOM log
        """
        name_lower = file_path.name.lower()
        return "recom" in name_lower

    def get_default_patterns(self) -> List[ErrorPattern]:
        """
        Get RECOM-specific error patterns.

        Returns
        -------
        List[ErrorPattern]
            List of RECOM error patterns
        """
        return [
            # RECOM errors
            ErrorPattern(
                pattern=r"RECOM.*(error|abort|failed)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.MODEL_CRASH,
                description="RECOM biogeochemistry error"
            ),

            # Negative concentrations
            ErrorPattern(
                pattern=r"negative.*(concentration|nutrient|phytoplankton|zooplankton)",
                severity=ErrorSeverity.ERROR,
                category=ErrorCategory.NUMERICAL_INSTABILITY,
                description="Negative tracer concentration"
            ),

            # Conservation errors
            ErrorPattern(
                pattern=r"(conservation|mass balance).*(violation|error)",
                severity=ErrorSeverity.WARNING,
                category=ErrorCategory.NUMERICAL_INSTABILITY,
                description="Conservation violation"
            ),
        ]

    def _scan_file_impl(
        self,
        file_path: Path,
        component: Optional[str],
        phase: Optional[str]
    ) -> List[ErrorMatch]:
        """Scan RECOM log file."""
        try:
            with open(file_path, 'r', encoding=self.encoding, errors=self.errors) as f:
                lines = f.readlines()
            return self._match_patterns_in_lines(file_path, lines, "recom", phase)
        except Exception as e:
            logger.error(f"Failed to read {file_path}: {e}")
            return []


# Register ESM-Tools specific scanners with the global registry
def register_esm_tools_scanners() -> None:
    """
    Register all ESM-Tools specific error scanners.

    Registers scanners for ESM-Tools workflow, ECHAM6, FESOM, OpenIFS, and RECOM.
    """
    register_custom_scanner(EsmToolsWorkflowErrorScanner())
    register_custom_scanner(Echam6ErrorScanner())
    register_custom_scanner(FesomErrorScanner())
    register_custom_scanner(OifsErrorScanner())
    register_custom_scanner(RecomErrorScanner())
    logger.info("Registered ESM-Tools specific error scanners")


# Auto-register on import
register_esm_tools_scanners()
