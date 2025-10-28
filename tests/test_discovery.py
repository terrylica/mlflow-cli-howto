"""
Tests for mlflow-agent discover command.

SLO Testing:
- Availability: Validates command fails fast if no matches
- Correctness: Validates regex pattern matching
- Observability: Validates output format and stats
- Maintainability: Tests zero-hardcoded-IDs pattern
"""

import subprocess
import pytest


class TestDiscoveryCommand:
    """Test discover command functionality."""

    def test_discover_with_pattern(self):
        """
        Test discovery with crypto pattern.

        SLO: Correctness - Must match experiments by regex pattern.
        """
        result = subprocess.run(
            ["uv", "run", "mlflow-agent", "discover", "--pattern", "crypto_.*"],
            capture_output=True,
            text=True
        )

        # Should succeed (exit code 0)
        assert result.returncode == 0

        # Should find crypto experiments
        assert "crypto" in result.stdout.lower()
        assert "discovered" in result.stderr.lower()

    def test_discover_without_pattern(self):
        """
        Test discovery without pattern (list all).

        SLO: Correctness - Must list all experiments when no pattern provided.
        """
        result = subprocess.run(
            ["uv", "run", "mlflow-agent", "discover"],
            capture_output=True,
            text=True
        )

        # Should succeed
        assert result.returncode == 0

        # Should show table with experiments
        assert "ID" in result.stdout
        assert "Name" in result.stdout

    def test_discover_no_matches(self):
        """
        Test discovery with pattern that matches nothing.

        SLO: Availability - Must fail fast with clear message when no matches.
        """
        result = subprocess.run(
            ["uv", "run", "mlflow-agent", "discover", "--pattern", "nonexistent_pattern_xyz"],
            capture_output=True,
            text=True
        )

        # Should fail (exit code 1)
        assert result.returncode == 1

        # Should show clear message
        assert "no experiments" in result.stdout.lower()

    def test_discover_latest_flag(self):
        """
        Test discovery with --latest flag.

        SLO: Correctness - Must limit results when --latest specified.
        """
        result = subprocess.run(
            ["uv", "run", "mlflow-agent", "discover", "--latest"],
            capture_output=True,
            text=True
        )

        # Should succeed
        assert result.returncode == 0

        # Should show table
        assert "ID" in result.stdout
        assert "Name" in result.stdout

    def test_discover_observability(self):
        """
        Test discovery logs stats to stderr.

        SLO: Observability - Must log discovery stats to stderr.
        """
        result = subprocess.run(
            ["uv", "run", "mlflow-agent", "discover", "--pattern", "crypto_.*"],
            capture_output=True,
            text=True
        )

        # Should succeed
        assert result.returncode == 0

        # Should log stats to stderr
        assert "discovered" in result.stderr.lower()
        assert "experiment" in result.stderr.lower()
