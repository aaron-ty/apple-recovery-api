
import logging
import sys
import os
from pathlib import Path
from src.core.config import config

def setup_logging():
    """Configure application logging"""
    
    handlers = [logging.StreamHandler(sys.stdout)]
    
    if config.DEBUG == False:
        try:
            # Get the project root directory (where main.py is)
            project_root = Path(__file__).parent.parent.parent
            log_dir = project_root / "src" / "logs"
            log_file = log_dir / "apple_recovery.log"
            
            # Create directory if it doesn't exist
            log_dir.mkdir(parents=True, exist_ok=True)
            
            # Test if we can write to the directory
            test_file = log_dir / ".write_test"
            try:
                test_file.touch()
                test_file.unlink()  # Clean up
                
                # Add file handler if we can write
                file_handler = logging.FileHandler(log_file)
                handlers.append(file_handler)
                print(f"Log file created at: {log_file}")
                
            except (PermissionError, OSError) as e:
                print(f"Warning: Cannot write to log directory {log_dir}: {e}")
                print("Falling back to console logging only")
                
        except Exception as e:
            print(f"Warning: Could not setup file logging: {e}")
            print("Falling back to console logging only")
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=handlers
    )
    
    logger = logging.getLogger(__name__)
    text = "file 'src/logs/apple_recovery.log' + terminal" if config.DEBUG == False else "terminal only" 
    logger.info(f"Logging configured (DEBUG={config.DEBUG}): {text}")
