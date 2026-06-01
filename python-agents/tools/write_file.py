import os

def write_file(path: str, content: str) -> str:
    """Create or overwrite a file with the given content."""
    try:
        # Resolve parent directories
        parent_dir = os.path.dirname(path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
            
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully wrote file: {path}"
    except Exception as e:
        return f"Error writing file: {str(e)}"
