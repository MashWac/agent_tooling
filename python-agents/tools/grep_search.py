import subprocess

def grep_search(query: str, path: str) -> str:
    """Find files containing the search pattern query under path."""
    try:
        res = subprocess.run(
            f"grep -rn --exclude-dir=node_modules --exclude-dir=.git '{query}' {path}",
            shell=True,
            capture_output=True,
            text=True,
            timeout=15
        )
        return res.stdout if res.stdout else "No matches found."
    except Exception as e:
        return f"Error executing grep search: {str(e)}"
