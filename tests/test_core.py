"""
Tests for mlflow_cli_agent.core module.

SLO Testing:
- Availability: Validates error handling when Doppler unavailable
- Correctness: Validates tracking URI construction
- Observability: Validates error messages are clear
- Maintainability: Tests core abstraction without external dependencies
"""

import pytest

from mlflow_cli_agent.core import MLflowCLI


class TestMLflowCLI:
    """Test MLflowCLI class."""

    def test_init_with_direct_uri(self):
        """
        Test initialization with direct tracking URI.

        SLO: Availability - Must work without Doppler when URI provided.
        """
        uri = "http://user:pass@localhost:5000"
        client = MLflowCLI(use_doppler=False, tracking_uri=uri)

        assert client.tracking_uri == uri
        assert client.get_tracking_uri() == uri

    def test_init_without_doppler_or_uri_fails(self):
        """
        Test initialization fails when neither Doppler nor URI provided.

        SLO: Availability - Must fail fast with clear error message.
        """
        with pytest.raises(RuntimeError, match="Either use_doppler=True or tracking_uri"):
            MLflowCLI(use_doppler=False, tracking_uri=None)

    def test_set_env(self):
        """
        Test setting environment variable.

        SLO: Correctness - Environment variable must be set correctly.
        """
        import os

        uri = "http://user:pass@localhost:5000"
        client = MLflowCLI(use_doppler=False, tracking_uri=uri)

        # Clear any existing value
        os.environ.pop("MLFLOW_TRACKING_URI", None)

        client.set_env()

        assert os.environ["MLFLOW_TRACKING_URI"] == uri

    def test_get_tracking_uri(self):
        """
        Test get_tracking_uri method.

        SLO: Correctness - Must return configured tracking URI.
        """
        uri = "http://user:pass@localhost:5000"
        client = MLflowCLI(use_doppler=False, tracking_uri=uri)

        assert client.get_tracking_uri() == uri

    def test_environment_parameter(self):
        """
        Test initialization with environment parameter.

        SLO: Correctness - Must load config from environment name.
        """
        # This test will use the actual config/mlflow_config.yaml
        client = MLflowCLI(environment="dev", use_doppler=False, tracking_uri="http://test:test@localhost:5000")

        assert client.environment == "dev"
        assert client.doppler_project == "claude-config"
        assert client.doppler_config == "dev"

    def test_environment_and_doppler_params_conflict(self):
        """
        Test initialization fails when both environment and doppler params provided.

        SLO: Availability - Must fail fast on conflicting parameters.
        """
        with pytest.raises(RuntimeError, match="Cannot specify both 'environment' and 'doppler"):
            MLflowCLI(environment="dev", doppler_project="test", doppler_config="dev")
