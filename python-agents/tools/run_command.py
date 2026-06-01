import subprocess

def run_command(command: str, cwd: str = None) -> str:
    """Execute a shell command locally with a timeout constraint."""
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
