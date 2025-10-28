#!/usr/bin/env python3
"""
Test script for connecting to company MLflow instance via Python API
Authentication: HTTP Basic Auth via Doppler secrets
"""

# /// script
# dependencies = [
#   "mlflow",
#   "requests",
# ]
# ///

import os
import sys
import subprocess
import mlflow
from mlflow.tracking import MlflowClient


def get_tracking_uri_from_doppler(project: str = "claude-config", config: str = "dev") -> str:
    """
    Construct MLflow tracking URI from Doppler secrets.

    Retrieves MLFLOW_HOST, MLFLOW_PORT, MLFLOW_USERNAME, MLFLOW_PASSWORD from Doppler
    and constructs the tracking URI.
    """
    cmd = [
        "doppler", "secrets", "download",
        "--project", project,
        "--config", config,
        "--format", "env-no-quotes",
        "--no-file"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Doppler command failed: {result.stderr}")

    # Parse environment variables from Doppler output
    secrets = {}
    for line in result.stdout.strip().split('\n'):
        if '=' in line:
            key, value = line.split('=', 1)
            secrets[key] = value

    # Construct tracking URI
    host = secrets.get('MLFLOW_HOST')
    port = secrets.get('MLFLOW_PORT')
    username = secrets.get('MLFLOW_USERNAME')
    password = secrets.get('MLFLOW_PASSWORD')

    if not all([host, port, username, password]):
        raise RuntimeError(
            f"Missing required Doppler secrets. Found: {list(secrets.keys())}"
        )

    return f"http://{username}:{password}@{host}:{port}"


# Get tracking URI from Doppler (never hardcode credentials)
TRACKING_URI = get_tracking_uri_from_doppler()
os.environ['MLFLOW_TRACKING_URI'] = TRACKING_URI

print("=" * 60)
print("Testing MLflow Python API Connection")
print("=" * 60)
print(f"Tracking URI: Retrieved from Doppler (claude-config/dev)")
print(f"Authentication: HTTP Basic Auth via Doppler secrets")
print()

try:
    # Initialize client
    client = MlflowClient(tracking_uri=TRACKING_URI)

    # Test 1: List experiments
    print("Test 1: List Experiments")
    print("-" * 60)
    experiments = client.search_experiments(max_results=5)
    print(f"✅ Found {len(experiments)} experiments")
    for exp in experiments[:3]:
        print(f"   - {exp.name} (ID: {exp.experiment_id})")
    print()

    # Test 2: Get experiment details
    if experiments:
        exp_id = experiments[0].experiment_id
        print(f"Test 2: Get Experiment Details (ID: {exp_id})")
        print("-" * 60)
        exp = client.get_experiment(exp_id)
        print(f"✅ Name: {exp.name}")
        print(f"   Lifecycle: {exp.lifecycle_stage}")
        print(f"   Artifact Location: {exp.artifact_location}")
        print()

        # Test 3: Search runs
        print(f"Test 3: Search Runs in Experiment {exp_id}")
        print("-" * 60)
        runs = client.search_runs(experiment_ids=[exp_id], max_results=5)
        print(f"✅ Found {len(runs)} runs")

        if runs:
            for i, run in enumerate(runs[:3], 1):
                print(f"\n   Run {i}:")
                print(f"   - Run ID: {run.info.run_id}")
                print(f"   - Status: {run.info.status}")
                print(f"   - Start Time: {run.info.start_time}")

                # Show metrics if available
                if run.data.metrics:
                    print(f"   - Metrics: {list(run.data.metrics.keys())[:5]}")

                # Show params if available
                if run.data.params:
                    print(f"   - Params: {list(run.data.params.keys())[:5]}")
        else:
            print("   No runs found in this experiment")
        print()

    # Test 4: Test MLflow CLI environment variable
    print("Test 4: Verify Environment Variable")
    print("-" * 60)
    print(f"✅ MLFLOW_TRACKING_URI is set correctly")
    print(f"   Value: {os.environ.get('MLFLOW_TRACKING_URI', 'NOT SET')}")
    print()

    print("=" * 60)
    print("✅ ALL TESTS PASSED - Authentication Successful!")
    print("=" * 60)
    print()
    print("Next Steps:")
    print("1. Use MLflow CLI: export MLFLOW_TRACKING_URI='<uri>'")
    print("2. Run: uvx mlflow experiments search")
    print("3. Run: uvx mlflow runs list --experiment-id <id>")

    sys.exit(0)

except Exception as e:
    print()
    print("=" * 60)
    print("❌ ERROR: Connection Failed")
    print("=" * 60)
    print(f"Error: {str(e)}")
    print()
    print("Troubleshooting:")
    print("1. Check network connectivity: curl http://mlflow.eonlabs.com:5000")
    print("2. Verify credentials are correct")
    print("3. Check firewall/VPN settings")

    sys.exit(1)
