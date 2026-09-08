"""
Structured logging for Jarvis AI / Stonic AI.
Replaces print() statements with proper logging.
"""

import logging
import sys
from pathlib import Path
from datetime import datetime


def setup_logging(name: str = "jarvis", level: str = "INFO") -> logging.Logger:
    """
    Configure structured logging with console + file output.
    
    Args:
        name: Logger name (e.g., 'jarvis', 'jarvis.memory', 'jarvis.soul')
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    
    if logger.handlers:
        return logger
    
    log_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(log_level)
    
    # Console handler (colored output for terminal)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_format = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S"
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    # File handler (detailed logs for debugging)
    try:
        log_dir = Path(__file__).parent.parent / "logs"
        log_dir.mkdir(exist_ok=True)
        log_file = log_dir / f"{name}.log"
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_format = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s (%(filename)s:%(lineno)d): %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)
    except Exception:
        pass  # File logging is optional
    
    return logger


# Pre-configured loggers for different modules
def get_logger(module: str = "jarvis") -> logging.Logger:
    """Get a module-specific logger."""
    loggers = {
        "jarvis": setup_logging("jarvis"),
        "memory": setup_logging("jarvis.memory"),
        "soul": setup_logging("jarvis.soul"),
        "skills": setup_logging("jarvis.skills"),
        "tts": setup_logging("jarvis.tts"),
        "llm": setup_logging("jarvis.llm"),
        "adb": setup_logging("jarvis.adb"),
        "server": setup_logging("jarvis.server"),
        "chrono": setup_logging("jarvis.chrono"),
        "telegram": setup_logging("jarvis.telegram"),
        "vector": setup_logging("jarvis.vector"),
    }
    return loggers.get(module, setup_logging(module))
