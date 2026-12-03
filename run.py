import os

from flask import cli

from app import create_app
from app.utils.server_banner import show_server_banner


app = create_app()

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "5000"))
DEBUG = os.getenv("FLASK_DEBUG") == "1"

# Disable the default Flask banner
cli.show_server_banner = lambda *args, **kwargs: None


if __name__ == "__main__":

    # Prevent duplicate banner when Flask reloads
    if os.getenv("WERKZEUG_RUN_MAIN") != "true":
        show_server_banner(
            app=app,
            host=HOST,
            port=PORT,
            debug=DEBUG
        )

    app.run(
        host=HOST,
        port=PORT,
        debug=DEBUG
    )