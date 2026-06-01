def replace_file_content(path: str, target: str, replacement: str) -> str:
    """Replace target text block inside a file with replacement text."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
            
        if target not in content:
            return f"Error: Target text block to replace was not found exactly in file '{path}'."
            
        # Replace the first occurrence
        content = content.replace(target, replacement, 1)
        
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
            
        return f"Successfully updated file: {path}"
    except Exception as e:
        return f"Error updating file: {str(e)}"
