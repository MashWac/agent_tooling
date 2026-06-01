import os

def list_dir(path: str) -> str:
    """List contents of a directory."""
    try:
        if not os.path.exists(path):
            return f"Error: Directory '{path}' does not exist."
        if not os.path.isdir(path):
            return f"Error: Path '{path}' is not a directory."
            
        items = os.listdir(path)
        output = []
        for item in items:
            full_path = os.path.join(path, item)
            is_dir = os.path.isdir(full_path)
            size = os.path.getsize(full_path) if not is_dir else 0
            tag = "[DIR]" if is_dir else "[FILE]"
            output.append(f"{tag} {item} ({size} bytes)")
        return "\n".join(output) if output else "Directory is empty."
    except Exception as e:
        return f"Error listing directory: {str(e)}"
