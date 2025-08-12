import logging
import sys
import os
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional, List, Dict, Any

from app.core.config import settings

# Determine logs directory based on environment
def get_logs_directory() -> Path:
    """Determine the appropriate logs directory for current environment."""
    
    # Check if we're in Docker container
    if os.path.exists("/app"):
        logs_dir = Path("/app/logs")
    else:
        # Development environment - use local logs directory
        logs_dir = Path("logs")
    
    # Create directory if it doesn't exist
    logs_dir.mkdir(exist_ok=True, parents=True)
    return logs_dir

# Get the logs directory for current environment
LOGS_DIR = get_logs_directory()

# Configure logging format for production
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


def setup_production_logging() -> logging.Logger:
    """
    Configure optimized logging for production TMS deployment.
    
    This setup provides:
    - Efficient batch logging for high-volume ANPR data
    - Structured log levels for different system components
    - Log rotation to prevent disk space issues
    - Performance optimization for Arabic-first TMS operations
    - Adaptive paths for development and production environments
    
    Returns:
        Configured application logger
    """
    
    # Create main application logger
    logger = logging.getLogger("app")
    logger.setLevel(logging.INFO)  # INFO level for production
    
    # Clear any existing handlers
    logger.handlers.clear()
    
    # Console handler for container logs (structured)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    
    # File handler for persistent logs with rotation (50MB per file, 10 backups)
    log_file_path = LOGS_DIR / "anpr_production.log"
    file_handler = RotatingFileHandler(
        str(log_file_path),
        maxBytes=50 * 1024 * 1024,  # 50MB per file
        backupCount=10,  # Keep 10 backup files (500MB total)
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    
    # Optimized formatter for production
    production_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    console_handler.setFormatter(production_formatter)
    file_handler.setFormatter(production_formatter)
    
    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    
    # Configure specific log levels for TMS components
    configure_component_logging()
    
    # Suppress overly verbose third-party logs
    suppress_third_party_logs()
    
    environment = "PRODUCTION" if str(LOGS_DIR).startswith("/app") else "DEVELOPMENT"
    logger.info(f"🚀 {environment} logging configured for Arabic TMS ANPR system")
    logger.info(f"📁 Logs directory: {LOGS_DIR}")
    
    return logger


def configure_component_logging():
    """Configure specific log levels for different TMS system components."""
    
    # ANPR Alert Processing - INFO level (batch logging enabled)
    logging.getLogger("app.services.alert_processor").setLevel(logging.INFO)
    
    # ANPR Aggregation Tasks - INFO level with performance monitoring
    logging.getLogger("app.tasks.anpr_aggregation_tasks").setLevel(logging.INFO)
    
    # ANPR Aggregation Service - DEBUG level for detailed metrics
    logging.getLogger("app.services.anpr_aggregation_service").setLevel(logging.DEBUG)
    
    # Background Tasks - INFO level
    logging.getLogger("app.tasks_module").setLevel(logging.INFO)
    
    # Database operations - WARNING level (reduces noise)
    logging.getLogger("app.core.db").setLevel(logging.WARNING)
    
    # API routes - INFO level
    logging.getLogger("app.api").setLevel(logging.INFO)


def suppress_third_party_logs():
    """Suppress overly verbose third-party library logs for production."""
    
    # SQLAlchemy - only warnings and errors
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.dialects").setLevel(logging.WARNING)
    
    # Uvicorn access logs - warning level only
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.error").setLevel(logging.INFO)
    
    # FastAPI - info level
    logging.getLogger("fastapi").setLevel(logging.INFO)
    
    # APScheduler - warning level
    logging.getLogger("apscheduler").setLevel(logging.WARNING)
    
    # HTTP clients - warning level
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


def get_performance_logger(component_name: str) -> logging.Logger:
    """
    Create a specialized performance logger for TMS components.
    
    Args:
        component_name: Name of the TMS component
        
    Returns:
        Performance-optimized logger
    """
    perf_logger = logging.getLogger(f"perf.{component_name}")
    perf_logger.setLevel(logging.INFO)
    
    if not perf_logger.handlers:
        # Dedicated performance log file with adaptive path
        perf_log_path = LOGS_DIR / f"performance_{component_name}.log"
        perf_handler = RotatingFileHandler(
            str(perf_log_path),
            maxBytes=20 * 1024 * 1024,  # 20MB per file
            backupCount=5,
            encoding="utf-8"
        )
        
        perf_formatter = logging.Formatter(
            '%(asctime)s - PERF - %(message)s',
            datefmt='%H:%M:%S'
        )
        
        perf_handler.setFormatter(perf_formatter)
        perf_logger.addHandler(perf_handler)
    
    return perf_logger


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
        file_path = str(LOGS_DIR / f"{name}.log")
    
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


# Initialize production logging system
app_logger = setup_production_logging()

# Create specialized performance loggers for key TMS components
anpr_perf_logger = get_performance_logger("anpr")
alert_perf_logger = get_performance_logger("alert")
aggregation_perf_logger = get_performance_logger("aggregation") 