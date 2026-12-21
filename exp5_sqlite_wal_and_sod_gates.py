"""Backwards-compatible re-export shim for Experiment E5-60."""

from benchmarks.exp5_sqlite_wal_and_sod_gates import *  # noqa: F401,F403

if __name__ == "__main__":
    import json

    print(json.dumps(run_experiment_5(), indent=2))
