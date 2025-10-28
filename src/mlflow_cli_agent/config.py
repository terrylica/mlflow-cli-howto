"""
Configuration management for multi-environment MLflow operations.

Intent: Enable dev/staging/prod separation via MLFLOW_ENV variable.
Abstraction: Hide environment-specific Doppler project/config mapping.

SLOs:
- Availability: Fail fast on missing/invalid config with clear errors
- Correctness: Validate all required fields before use
- Observability: Log environment loaded (not credentials)
- Maintainability: Single config file for all environments
"""

import os
from pathlib import Path
from typing import Dict, Optional

import yaml


class EnvironmentConfig:
    """Configuration for a single MLflow environment."""

    def __init__(self, name: str, data: Dict[str, any]):
        """
        Initialize environment configuration.

        Args:
            name: Environment name (dev/staging/prod)
            data: Configuration dictionary from YAML

        Raises:
            RuntimeError: If required fields missing or invalid
        """
        self.name = name
        self.description = data.get("description", "")

        # Validate Doppler configuration
        if "doppler" not in data:
            raise RuntimeError(
                f"Environment '{name}' missing required 'doppler' configuration"
            )

        doppler = data["doppler"]
        if "project" not in doppler:
            raise RuntimeError(
                f"Environment '{name}' missing required 'doppler.project'"
            )
        if "config" not in doppler:
            raise RuntimeError(
                f"Environment '{name}' missing required 'doppler.config'"
            )

        self.doppler_project = doppler["project"]
        self.doppler_config = doppler["config"]
        self.tracking_uri = data.get("tracking_uri")  # Optional override


class ConfigLoader:
    """
    Load and validate MLflow configuration from YAML file.

    Intent: Provide environment-specific configuration without hardcoded values.
    Abstraction: Hide YAML parsing and validation complexity.

    SLOs:
    - Availability: Fail fast if config file missing or invalid
    - Correctness: Validate schema before returning any config
    - Observability: Clear error messages for all validation failures
    - Maintainability: Single load point for all configuration
    """

    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize configuration loader.

        Args:
            config_path: Path to mlflow_config.yaml (default: config/mlflow_config.yaml)

        Raises:
            RuntimeError: If config file not found
            RuntimeError: If config file invalid YAML
            RuntimeError: If config schema validation fails
        """
        if config_path is None:
            # Default to config/mlflow_config.yaml relative to project root
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "config" / "mlflow_config.yaml"

        self.config_path = Path(config_path)

        if not self.config_path.exists():
            raise RuntimeError(
                f"Config file not found: {self.config_path}. "
                f"Expected config/mlflow_config.yaml in project root."
            )

        try:
            with open(self.config_path, "r") as f:
                self.config = yaml.safe_load(f)
        except yaml.YAMLError as e:
            raise RuntimeError(
                f"Invalid YAML in config file {self.config_path}: {e}"
            ) from e
        except Exception as e:
            raise RuntimeError(
                f"Failed to read config file {self.config_path}: {e}"
            ) from e

        self._validate()

    def _validate(self) -> None:
        """
        Validate configuration schema.

        Raises:
            RuntimeError: If validation fails
        """
        if "version" not in self.config:
            raise RuntimeError("Config missing required 'version' field")

        if "environments" not in self.config:
            raise RuntimeError("Config missing required 'environments' field")

        environments = self.config["environments"]
        if not isinstance(environments, dict):
            raise RuntimeError("'environments' must be a dictionary")

        if not environments:
            raise RuntimeError("'environments' must contain at least one environment")

        # Validate default_environment if specified
        default_env = self.config.get("default_environment")
        if default_env and default_env not in environments:
            raise RuntimeError(
                f"default_environment '{default_env}' not found in environments. "
                f"Available: {list(environments.keys())}"
            )

        # Validate each environment
        self.environments = {}
        for env_name, env_data in environments.items():
            self.environments[env_name] = EnvironmentConfig(env_name, env_data)

    def get_environment(self, name: Optional[str] = None) -> EnvironmentConfig:
        """
        Get configuration for specified environment.

        Args:
            name: Environment name (dev/staging/prod). If None, uses default_environment.

        Returns:
            EnvironmentConfig for the specified environment

        Raises:
            RuntimeError: If environment not found
            RuntimeError: If name is None and no default_environment set
        """
        if name is None:
            name = self.config.get("default_environment")
            if name is None:
                raise RuntimeError(
                    "No environment specified and no default_environment in config. "
                    f"Available environments: {list(self.environments.keys())}"
                )

        if name not in self.environments:
            raise RuntimeError(
                f"Environment '{name}' not found in config. "
                f"Available: {list(self.environments.keys())}"
            )

        return self.environments[name]

    def list_environments(self) -> list[str]:
        """
        List all available environment names.

        Returns:
            List of environment names
        """
        return list(self.environments.keys())
