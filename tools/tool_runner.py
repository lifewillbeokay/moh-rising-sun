"""Bounded tool execution with local logs and reproducible input hashes."""
import hashlib
import os
import signal
import subprocess


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(args, directory, log, env=None, *, limit=45, attempts=1, fresh_output=None):
    """Kill stalled process groups. Only callers that opt in retry a timeout."""
    with log.open("wb", buffering=0) as output:
        for attempt in range(1, attempts + 1):
            if fresh_output is not None:
                fresh_output.unlink(missing_ok=True)
            process = subprocess.Popen([str(a) for a in args], cwd=directory, env=env,
                                       stdout=output, stderr=subprocess.STDOUT,
                                       start_new_session=True)
            try:
                result = process.wait(timeout=limit)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                output.write(f"\nAttempt {attempt}/{attempts} timed out after {limit}s\n".encode())
                continue
            if result:
                raise RuntimeError(f"Tool exited {result}; see {log}")
            return
    raise RuntimeError(f"Tool timed out; see {log}")
