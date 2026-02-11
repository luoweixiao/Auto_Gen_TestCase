"""
AI TestGen API Module

This module provides FastAPI-based RESTful API endpoints for the AI TestGen system.
It includes initialization, routing, and middleware components for secure and scalable
API operations.

Example:
    >>> from ai_testgen.api import app
    >>> uvicorn.run(app, host="0.0.0.0", port=8000)
"""

__version__ = "1.0.0"
__author__ = "AI TestGen Team"
__license__ = "MIT"

from .main import app

__all__ = ["app", "__version__"]
