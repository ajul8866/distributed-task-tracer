# stdlib
import os
import json
from typing import Any, Dict

# 3rd party
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

# local
from . import __version__

APP = FastAPI(title="Distributed Task Tracer", version=__version__)
APP.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@APP.get("/api")
def api() -> JSONResponse:
    """A static JSON API endpoint for version information and configuration."""
    # In a real application, this might pull from a configuration file.
    api_data: Dict[str, Any] = {
        "version": __version__,
        "name": "Distributed Task Tracer API",
        "description": "API for the distributed-task-tracer project.",
        "configuration": {
            "log_level": os.getenv("LOG_LEVEL", "INFO"),
        },
    }
    return JSONResponse(content=api_data)


def mount_ui(app: FastAPI, path: str) -> None:
    """Mounts the static files for the web UI."""
    # The UI directory would contain the built frontend application.
    ui_dir = os.path.join(os.path.dirname(__file__), "ui", "dist")
    if os.path.exists(ui_dir):
        app.mount(path, StaticFiles(directory=ui_dir, html=True), name="ui")
    else:
        # For development, serve a simple message if the UI is not built.
        @app.get(path, include_in_schema=False)
        def placeholder_ui() -> JSONResponse:
            return JSONResponse(
                status_code=404,
                content={"message": "Web UI not built. See README for build instructions."},
            )


# Mount the UI under the / path when this module is imported.
mount_ui(APP, "/")
