import logging
from logging.handlers import TimedRotatingFileHandler
import os

_logging_configured = False

def setup_logging():
    global _logging_configured
    if _logging_configured:
        return
        
    # Ensure the logs directory exists relative to the project root
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    logs_dir = os.path.join(project_root, 'logs')
    os.makedirs(logs_dir, exist_ok=True)

    log_formatter = logging.Formatter('%(asctime)s - %(levelname)s - [%(name)s] %(message)s')

    # File handler: rotates daily at midnight, keeps logs for 7 days
    file_handler = TimedRotatingFileHandler(
        filename=os.path.join(logs_dir, 'agent_api.log'),
        when='midnight',
        interval=1,
        backupCount=7
    )
    file_handler.setFormatter(log_formatter)

    # Console handler: still outputs to terminal
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(log_formatter)

    logging.basicConfig(
        level=logging.INFO,
        handlers=[file_handler, console_handler],
        force=True # Force override any existing basic config setup
    )
    
    _logging_configured = True
