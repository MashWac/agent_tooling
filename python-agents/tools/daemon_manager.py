import subprocess
import threading
import json
import os
import time

class DaemonManager:
    _instance = None
    
    @classmethod
    def get_instance(cls):
        return cls._instance

    def __init__(self, directory_path: str):
        self.directory_path = directory_path
        self.process = None
        self.thread = None
        self.errors = {}  # filepath -> list of error dicts
        self.is_running = False
        DaemonManager._instance = self

    def start(self):
        # Detect if it is a Flutter project
        pubspec_path = os.path.join(self.directory_path, "pubspec.yaml")
        # Also check subdirectories (like mindful_clarity/pubspec.yaml)
        is_flutter = os.path.exists(pubspec_path)
        flutter_dir = self.directory_path
        if not is_flutter:
            for root, dirs, files in os.walk(self.directory_path):
                if "pubspec.yaml" in files:
                    is_flutter = True
                    flutter_dir = root
                    break
        
        if not is_flutter:
            return
        
        print(f"Flutter project detected at {flutter_dir}. Starting flutter analyze daemon...")
        try:
            self.process = subprocess.Popen(
                ["flutter", "analyze", "--daemon"],
                cwd=flutter_dir,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            self.is_running = True
            self.thread = threading.Thread(target=self._read_stdout, daemon=True)
            self.thread.start()
        except Exception as e:
            print(f"Failed to start flutter analyze daemon: {str(e)}")

    def _read_stdout(self):
        while self.is_running and self.process:
            try:
                line = self.process.stdout.readline()
                if not line:
                    break
                line = line.strip()
                if not line.startswith("[") or not line.endswith("]"):
                    continue
                data_list = json.loads(line)
                for data in data_list:
                    event = data.get("event")
                    if event == "analysis.errors":
                        params = data.get("params", {})
                        file_path = params.get("file")
                        errors = params.get("errors", [])
                        if file_path:
                            self.errors[file_path] = errors
            except Exception as e:
                pass

    def get_analysis_output(self) -> str:
        # Format current errors to match "flutter analyze" output
        if not self.is_running:
            return "Error: Flutter analyze daemon is not running."
        
        # Wait a tiny moment to let analysis catch up if changes were just made
        time.sleep(0.5)
        
        output_lines = ["Analyzing project..."]
        total_errors = 0
        
        for file_path, errors in self.errors.items():
            if not errors:
                continue
            relative_path = os.path.relpath(file_path, self.directory_path)
            for err in errors:
                severity = err.get("severity", "error").lower()
                message = err.get("message", "")
                code = err.get("code", "")
                line = err.get("line", 1)
                column = err.get("column", 1)
                output_lines.append(f"  {severity} • {message} • {relative_path}:{line}:{column} • {code}")
                total_errors += 1
        
        if total_errors == 0:
            return "Analyzing project..\nNo issues found!"
        
        return "\n".join(output_lines)

    def stop(self):
        self.is_running = False
        DaemonManager._instance = None
        if self.process:
            try:
                self.process.terminate()
                self.process.stdin.close()
                self.process.stdout.close()
                self.process.stderr.close()
            except Exception:
                pass
            self.process = None
        if self.thread:
            self.thread.join(timeout=1.0)
            self.thread = None
