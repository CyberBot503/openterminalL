"""Launch script — ensures correct PYTHONPATH and starts uvicorn."""
import os
import sys

# Ensure the backend directory is on the path and is the working directory
backend_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, backend_dir)
os.chdir(backend_dir)

import uvicorn
uvicorn.run("main:app", host="0.0.0.0", port=8000)
