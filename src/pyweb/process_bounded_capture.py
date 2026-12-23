"""Capture output from trusted, explicitly allowlisted POSIX commands."""
from dataclasses import dataclass, field
import os
import selectors
import signal
import subprocess
import time

from .cli_safe_subprocess_execution import subprocess_policy_plan


@dataclass(frozen=True)
class ProcessResult:
    returncode: int
    stdout: bytes = field(repr=False)
    stderr: bytes = field(repr=False)
    seconds: float

    @property
    def success(self):
        return self.returncode == 0

    def report(self):
        return {"returncode": self.returncode, "success": self.success,
                "stdout_bytes": len(self.stdout), "stderr_bytes": len(self.stderr),
                "seconds": self.seconds}

    def require_success(self):
        if not self.success:
            raise RuntimeError("Command failed")
        return self


class ProcessBudgetExceeded(RuntimeError):
    pass


def _terminate(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    finally:
        process.wait()


def capture_command(argv, *, cwd, root, allowed, environment=None,
                    environment_names=(), timeout=30, max_output_bytes=1048576,
                    max_stream_bytes=None):
    """Return output only after completion; no shell or inherited environment.

    This is not a sandbox. Trusted executables may start descendants outside
    the original process group; the caller must supply an appropriate sandbox
    when isolation beyond process-group cleanup is required.
    """
    if os.name != "posix":
        raise NotImplementedError("POSIX process capture required")
    if type(max_output_bytes) is not int or not 1 <= max_output_bytes <= 16777216:
        raise ValueError("Invalid output budget")
    if max_stream_bytes is None:
        max_stream_bytes = max_output_bytes
    if type(max_stream_bytes) is not int or not 1 <= max_stream_bytes <= max_output_bytes:
        raise ValueError("Invalid stream budget")
    plan = subprocess_policy_plan(argv, cwd=cwd, root=root, allowed=allowed,
                                  environment=environment, environment_names=environment_names,
                                  timeout=timeout)
    start = time.monotonic()
    deadline = start + plan["timeout"]
    process = subprocess.Popen(plan["argv"], cwd=plan["cwd"], env=plan["env"],
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, shell=False, start_new_session=True)
    buffers = {"stdout": bytearray(), "stderr": bytearray()}
    completed = False
    try:
        with selectors.DefaultSelector() as selector:
            for name in buffers:
                stream = getattr(process, name)
                os.set_blocking(stream.fileno(), False)
                selector.register(stream, selectors.EVENT_READ, name)
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("Command exceeded deadline")
                ready = selector.select(remaining)
                if not ready:
                    raise TimeoutError("Command exceeded deadline")
                for key, _ in ready:
                    name = key.data
                    total = sum(map(len, buffers.values()))
                    capacity = min(max_output_bytes - total,
                                   max_stream_bytes - len(buffers[name]))
                    try:
                        chunk = os.read(key.fileobj.fileno(), min(65536, capacity + 1))
                    except BlockingIOError:
                        continue
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    if len(chunk) > capacity:
                        raise ProcessBudgetExceeded("Command output exceeds budget")
                    buffers[name].extend(chunk)
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Command exceeded deadline")
        try:
            code = process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            raise TimeoutError("Command exceeded deadline") from None
        completed = True
        return ProcessResult(code, bytes(buffers["stdout"]), bytes(buffers["stderr"]),
                             time.monotonic() - start)
    finally:
        try:
            if not completed:
                _terminate(process)
        finally:
            process.stdout.close()
            process.stderr.close()
