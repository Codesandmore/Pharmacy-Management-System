#!/usr/bin/env python
"""
Simple server runner script
"""
import os
import sys
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)
logger = logging.getLogger("server-runner")

try:
    # Add current directory to Python path
    current_dir = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, current_dir)
    
    # Ensure we're in the right directory
    os.chdir(current_dir)
    logger.info(f"Working directory: {os.getcwd()}")
    logger.info(f"Python path includes: {current_dir}")
    
    # Now import and run
    if __name__ == "__main__":
        import uvicorn
        
        # Use import string for reload to work
        logger.info("Starting server on http://127.0.0.1:8000")
        uvicorn.run(
            "app.main:app",  # Import string instead of app object
            host="127.0.0.1",
            port=8000,
            reload=True,
            log_level="info"
        )
except Exception as e:
    logger.error(f"Error starting server: {str(e)}", exc_info=True)
    sys.exit(1)