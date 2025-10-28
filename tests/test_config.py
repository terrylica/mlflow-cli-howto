"""
Tests for mlflow_cli_agent.config module.

SLO Testing:
- Availability: Validates fail-fast behavior on missing/invalid config
- Correctness: Validates schema enforcement and environment resolution
- Observability: Validates error messages are clear
- Maintainability: Tests config abstraction without external dependencies
"""

import pytest
from pathlib import Path
import tempfile
import yaml

from mlflow_cli_agent.config import ConfigLoader, EnvironmentConfig


class TestEnvironmentConfig:
    """Test EnvironmentConfig class."""

    def test_valid_environment(self):
        """
        Test initialization with valid environment data.

        SLO: Correctness - Must parse valid config correctly.
        """
        data = {
            "description": "Development environment",
            "doppler": {
                "project": "test-project",
                "config": "dev"
            }
        }

        env = EnvironmentConfig("dev", data)

        assert env.name == "dev"
        assert env.description == "Development environment"
        assert env.doppler_project == "test-project"
        assert env.doppler_config == "dev"
        assert env.tracking_uri is None

    def test_environment_with_tracking_uri(self):
        """
        Test environment with optional tracking URI.

        SLO: Correctness - Must support optional tracking_uri override.
        """
        data = {
            "doppler": {
                "project": "test-project",
                "config": "dev"
            },
            "tracking_uri": "http://localhost:5000"
        }

        env = EnvironmentConfig("dev", data)

        assert env.tracking_uri == "http://localhost:5000"

    def test_missing_doppler_config(self):
        """
        Test initialization fails when doppler config missing.

        SLO: Availability - Must fail fast with clear error.
        """
        data = {"description": "Test"}

        with pytest.raises(RuntimeError, match="missing required 'doppler' configuration"):
            EnvironmentConfig("dev", data)

    def test_missing_doppler_project(self):
        """
        Test initialization fails when doppler.project missing.

        SLO: Availability - Must fail fast with clear error.
        """
        data = {
            "doppler": {
                "config": "dev"
            }
        }

        with pytest.raises(RuntimeError, match="missing required 'doppler.project'"):
            EnvironmentConfig("dev", data)

    def test_missing_doppler_config_key(self):
        """
        Test initialization fails when doppler.config missing.

        SLO: Availability - Must fail fast with clear error.
        """
        data = {
            "doppler": {
                "project": "test-project"
            }
        }

        with pytest.raises(RuntimeError, match="missing required 'doppler.config'"):
            EnvironmentConfig("dev", data)


class TestConfigLoader:
    """Test ConfigLoader class."""

    def test_load_valid_config(self):
        """
        Test loading valid configuration file.

        SLO: Correctness - Must parse valid YAML correctly.
        """
        config_data = {
            "version": "1.0.0",
            "default_environment": "dev",
            "environments": {
                "dev": {
                    "doppler": {
                        "project": "test-project",
                        "config": "dev"
                    }
                }
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            config_path = f.name

        try:
            loader = ConfigLoader(Path(config_path))

            assert loader.config["version"] == "1.0.0"
            assert loader.config["default_environment"] == "dev"
            assert "dev" in loader.environments
        finally:
            Path(config_path).unlink()

    def test_missing_config_file(self):
        """
        Test fails when config file not found.

        SLO: Availability - Must fail fast with clear error.
        """
        with pytest.raises(RuntimeError, match="Config file not found"):
            ConfigLoader(Path("/nonexistent/config.yaml"))

    def test_invalid_yaml(self):
        """
        Test fails when YAML is malformed.

        SLO: Availability - Must fail fast with clear error.
        """
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("invalid: yaml: content: [")
            config_path = f.name

        try:
            with pytest.raises(RuntimeError, match="Invalid YAML"):
                ConfigLoader(Path(config_path))
        finally:
            Path(config_path).unlink()

    def test_missing_version(self):
        """
        Test fails when version field missing.

        SLO: Availability - Must validate required fields.
        """
        config_data = {
            "environments": {
                "dev": {
                    "doppler": {"project": "test", "config": "dev"}
                }
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            config_path = f.name

        try:
            with pytest.raises(RuntimeError, match="missing required 'version' field"):
                ConfigLoader(Path(config_path))
        finally:
            Path(config_path).unlink()

    def test_missing_environments(self):
        """
        Test fails when environments field missing.

        SLO: Availability - Must validate required fields.
        """
        config_data = {"version": "1.0.0"}

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            config_path = f.name

        try:
            with pytest.raises(RuntimeError, match="missing required 'environments' field"):
                ConfigLoader(Path(config_path))
        finally:
            Path(config_path).unlink()

    def test_invalid_default_environment(self):
        """
        Test fails when default_environment doesn't exist.

        SLO: Correctness - Must validate environment references.
        """
        config_data = {
            "version": "1.0.0",
            "default_environment": "nonexistent",
            "environments": {
                "dev": {
                    "doppler": {"project": "test", "config": "dev"}
                }
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            config_path = f.name

        try:
            with pytest.raises(RuntimeError, match="default_environment 'nonexistent' not found"):
                ConfigLoader(Path(config_path))
        finally:
            Path(config_path).unlink()

    def test_get_environment_by_name(self):
        """
        Test retrieving environment by name.

        SLO: Correctness - Must return correct environment config.
        """
        config_data = {
            "version": "1.0.0",
            "environments": {
                "dev": {
                    "doppler": {"project": "test", "config": "dev"}
                },
                "prod": {
                    "doppler": {"project": "test", "config": "prod"}
                }
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            config_path = f.name

        try:
            loader = ConfigLoader(Path(config_path))
            env = loader.get_environment("prod")

            assert env.name == "prod"
            assert env.doppler_config == "prod"
        finally:
            Path(config_path).unlink()

    def test_get_default_environment(self):
        """
        Test retrieving default environment when name not specified.

        SLO: Correctness - Must use default_environment when name is None.
        """
        config_data = {
            "version": "1.0.0",
            "default_environment": "dev",
            "environments": {
                "dev": {
                    "doppler": {"project": "test", "config": "dev"}
                }
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            config_path = f.name

        try:
            loader = ConfigLoader(Path(config_path))
            env = loader.get_environment(None)

            assert env.name == "dev"
        finally:
            Path(config_path).unlink()

    def test_get_environment_not_found(self):
        """
        Test fails when environment doesn't exist.

        SLO: Availability - Must fail fast with clear error.
        """
        config_data = {
            "version": "1.0.0",
            "environments": {
                "dev": {
                    "doppler": {"project": "test", "config": "dev"}
                }
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            config_path = f.name

        try:
            loader = ConfigLoader(Path(config_path))

            with pytest.raises(RuntimeError, match="Environment 'staging' not found"):
                loader.get_environment("staging")
        finally:
            Path(config_path).unlink()

    def test_list_environments(self):
        """
        Test listing all available environments.

        SLO: Observability - Must expose available environments.
        """
        config_data = {
            "version": "1.0.0",
            "environments": {
                "dev": {
                    "doppler": {"project": "test", "config": "dev"}
                },
                "staging": {
                    "doppler": {"project": "test", "config": "staging"}
                },
                "prod": {
                    "doppler": {"project": "test", "config": "prod"}
                }
            }
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump(config_data, f)
            config_path = f.name

        try:
            loader = ConfigLoader(Path(config_path))
            envs = loader.list_environments()

            assert set(envs) == {"dev", "staging", "prod"}
        finally:
            Path(config_path).unlink()
