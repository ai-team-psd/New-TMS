import logging
import sys
import os
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional, List, Dict, Any

from app.core.config import settings

# Create logs directory if it doesn't exist
logs_dir = Path("logs")
logs_dir.mkdir(exist_ok=True)

# Configure logging format
log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
date_format = "%Y-%m-%d %H:%M:%S"

# Logger levels
TRACE = 5
logging.addLevelName(TRACE, "TRACE")


class CustomLogger(logging.Logger):
    def trace(self, msg: str, *args: Any, **kwargs: Any) -> None:
        """Log 'msg % args' with severity 'TRACE'."""
        if self.isEnabledFor(TRACE):
            self._log(TRACE, msg, args, **kwargs)


logging.setLoggerClass(CustomLogger)


def get_logger(
    name: str,
    log_level: Optional[str] = None,
    file_path: Optional[str] = None,
) -> logging.Logger:
    """
    Create a logger instance with console and file handlers.
    
    Args:
        name: The name of the logger
        log_level: The log level (defaults to settings.LOG_LEVEL or INFO)
        file_path: The path to the log file (defaults to logs/{name}.log)
        
    Returns:
        A configured logger instance
    """
    # Set default log level from settings or fallback to INFO
    if log_level is None:
        log_level = getattr(settings, "LOG_LEVEL", "INFO")
    
    # Get the numeric log level
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    
    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(numeric_level)
    
    # Return logger if handlers already configured
    if logger.handlers:
        return logger
    
    # Create formatter
    formatter = logging.Formatter(log_format, date_format)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler
    if file_path is None:
        file_path = f"logs/{name}.log"
    
    # Ensure parent directory exists
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    # Rotating file handler - 10MB max size, keep 5 backups
    file_handler = RotatingFileHandler(
        file_path,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger


# Application-wide logger instance
app_logger = get_logger("app", file_path="logs/app.log") 