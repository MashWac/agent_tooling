import subprocess
from tools.daemon_manager import DaemonManager

def run_command(command: str, cwd: str = None) -> str:
    """Execute a shell command locally with a timeout constraint."""
    # Intercept flutter analyze commands if the daemon is active
    if "flutter analyze" in command:
        dm = DaemonManager.get_instance()
        if dm and dm.is_running:
            output = dm.get_analysis_output()
            # If there are errors, we return exit code 1 to indicate a lint failure, otherwise 0
            exit_code = 1 if "error •" in output or "info •" in output or "warning •" in output else 0
            return f"Exit code: {exit_code}\nOutput:\n{output} (Served from flutter analyze daemon)"

    try:
        res = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=30
        )
        output = res.stdout
        if res.stderr:
            output += "\nSTDERR:\n" + res.stderr
        return f"Exit code: {res.returncode}\nOutput:\n{output}"
    except subprocess.TimeoutExpired:
        return "Error: Command execution timed out after 30 seconds."
    except Exception as e:
        return f"Error executing command: {str(e)}"
