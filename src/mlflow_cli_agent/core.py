"""
Core MLflow CLI abstraction with Doppler credential management.

Intent: Provide MLflow tracking URI without exposing credential details.
Abstraction: Hide Doppler subprocess calls and secret parsing.
"""

import os
import subprocess
from typing import Optional

from mlflow_cli_agent.config import ConfigLoader


class MLflowCLI:
    """
    MLflow CLI wrapper with Doppler-based credential management.

    SLOs:
    - Availability: Fails fast with clear errors if Doppler unavailable
    - Correctness: Validates all required secrets before URI construction
    - Observability: Logs secret keys retrieved (not values)
    - Maintainability: Single abstraction for all Doppler-based MLflow access
    """

    def __init__(
        self,
        environment: Optional[str] = None,
        doppler_project: Optional[str] = None,
        doppler_config: Optional[str] = None,
        use_doppler: bool = True,
        tracking_uri: Optional[str] = None,
    ):
        """
        Initialize MLflow CLI wrapper.

        Args:
            environment: Environment name (dev/staging/prod) - loads from config/mlflow_config.yaml
            doppler_project: Doppler project name (deprecated, use environment instead)
            doppler_config: Doppler config name (deprecated, use environment instead)
            use_doppler: If True, retrieve credentials from Doppler
            tracking_uri: Direct tracking URI (if use_doppler=False)

        Raises:
            RuntimeError: If use_doppler=True but Doppler secrets missing
            RuntimeError: If use_doppler=False but tracking_uri not provided
            RuntimeError: If environment and doppler_project/doppler_config both provided
            RuntimeError: If neither environment nor doppler_project/doppler_config provided
        """
        self.use_doppler = use_doppler
        self.environment = environment

        # Resolve Doppler configuration
        if environment is not None:
            # New config-based approach
            if doppler_project is not None or doppler_config is not None:
                raise RuntimeError(
                    "Cannot specify both 'environment' and 'doppler_project'/'doppler_config'. "
                    "Use 'environment' (preferred) or direct parameters (deprecated)."
                )

            config_loader = ConfigLoader()
            env_config = config_loader.get_environment(environment)
            self.doppler_project = env_config.doppler_project
            self.doppler_config = env_config.doppler_config

            # Override with direct tracking URI if specified in config
            if env_config.tracking_uri and not tracking_uri:
                tracking_uri = env_config.tracking_uri
                use_doppler = False

        elif doppler_project is not None and doppler_config is not None:
            # Backward compatibility: direct Doppler parameters
            self.doppler_project = doppler_project
            self.doppler_config = doppler_config

        elif use_doppler:
            # No config provided and use_doppler=True - try default environment
            config_loader = ConfigLoader()
            env_config = config_loader.get_environment(None)  # Uses default
            self.doppler_project = env_config.doppler_project
            self.doppler_config = env_config.doppler_config
            self.environment = env_config.name

        if use_doppler:
            self.tracking_uri = self._get_tracking_uri_from_doppler()
        elif tracking_uri:
            self.tracking_uri = tracking_uri
        else:
            raise RuntimeError(
                "Either use_doppler=True or tracking_uri must be provided"
            )

    def _get_tracking_uri_from_doppler(self) -> str:
        """
        Retrieve MLflow tracking URI from Doppler secrets.

        Intent: Construct tracking URI from atomic secrets without exposure.

        Returns:
            MLflow tracking URI in format: http://user:pass@host:port

        Raises:
            RuntimeError: If Doppler command fails
            RuntimeError: If required secrets (MLFLOW_HOST, MLFLOW_PORT,
                         MLFLOW_USERNAME, MLFLOW_PASSWORD) are missing
        """
        cmd = [
            "doppler",
            "secrets",
            "download",
            "--project",
            self.doppler_project,
            "--config",
            self.doppler_config,
            "--format",
            "env-no-quotes",
            "--no-file",
        ]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(
                f"Doppler command failed (project={self.doppler_project}, "
                f"config={self.doppler_config}): {e.stderr}"
            ) from e
        except FileNotFoundError as e:
            raise RuntimeError(
                "Doppler CLI not found. Install: brew install doppler"
            ) from e

        # Parse secrets from env format output
        secrets = {}
        for line in result.stdout.strip().split("\n"):
            if "=" in line:
                key, value = line.split("=", 1)
                secrets[key] = value

        # Validate required secrets
        required = ["MLFLOW_HOST", "MLFLOW_PORT", "MLFLOW_USERNAME", "MLFLOW_PASSWORD"]
        missing = [key for key in required if key not in secrets]

        if missing:
            raise RuntimeError(
                f"Missing required Doppler secrets: {', '.join(missing)}. "
                f"Found secrets: {list(secrets.keys())}"
            )

        # Construct tracking URI
        return (
            f"http://{secrets['MLFLOW_USERNAME']}:{secrets['MLFLOW_PASSWORD']}"
            f"@{secrets['MLFLOW_HOST']}:{secrets['MLFLOW_PORT']}"
        )

    def get_tracking_uri(self) -> str:
        """
        Get MLflow tracking URI for environment variable or client initialization.

        Intent: Provide tracking URI regardless of source (Doppler or direct).

        Returns:
            MLflow tracking URI
        """
        return self.tracking_uri

    def set_env(self) -> None:
        """
        Set MLFLOW_TRACKING_URI environment variable.

        Intent: Configure environment for mlflow CLI commands.
        Side effect: Modifies os.environ
        """
        os.environ["MLFLOW_TRACKING_URI"] = self.tracking_uri

    def run_command(self, args: list[str]) -> subprocess.CompletedProcess:
        """
        Execute mlflow CLI command with configured tracking URI.

        Intent: Run MLflow commands with automatic credential injection.

        Args:
            args: MLflow CLI arguments (e.g., ["experiments", "search"])

        Returns:
            CompletedProcess with stdout, stderr, returncode

        Raises:
            subprocess.CalledProcessError: If mlflow command fails
        """
        cmd = ["uvx", "mlflow"] + args
        env = os.environ.copy()
        env["MLFLOW_TRACKING_URI"] = self.tracking_uri

        return subprocess.run(cmd, env=env, capture_output=True, text=True, check=True)
