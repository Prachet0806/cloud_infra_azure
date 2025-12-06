import subprocess
from typing import List


def run_cli(
    cmd: List[str],
    check: bool = True,
    capture_output: bool = True,
    text: bool = True,
) -> subprocess.CompletedProcess:
    """
    Run a CLI command (e.g., az ...) and return the CompletedProcess.

    This is a helper for cases where the Azure SDK does not expose
    a convenient API or for quick diagnostics.
    """
    result = subprocess.run(
        cmd,
        check=check,
        capture_output=capture_output,
        text=text,
    )
    return result
