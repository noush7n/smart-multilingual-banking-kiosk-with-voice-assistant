from flask import Flask, jsonify, request

from backend import config, db
from backend.routes import cheque_routes, kyc_routes, passbook_routes, statement_routes
from backend.utils.responses import ApiError, error


def create_app(test_config=None):
    # The frontend folder is served as-is, so /passbook.html etc. just work.
    app = Flask(__name__, static_folder=str(config.FRONTEND_DIR), static_url_path="")

    app.config.update(
        DATABASE=str(config.DATABASE_PATH),
        DEFAULT_ACCOUNT_NUMBER=config.DEFAULT_ACCOUNT_NUMBER,
        PRINT_DELAY_SECONDS=config.PRINT_DELAY_SECONDS,
        MAX_CONTENT_LENGTH=config.MAX_UPLOAD_BYTES,
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    for module in (statement_routes, passbook_routes, cheque_routes, kyc_routes):
        app.register_blueprint(module.bp, url_prefix="/api")

    @app.get("/")
    def home():
        return app.send_static_file("index.html")
    @app.get("/help.html")
    def help_page():
        return app.send_static_file("help.html")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    # ---- errors: always JSON under /api ----
    # IMPORTANT: the frontend treats HTTP 404 as "use demo data", so real errors
    # must never be 404. Only an unknown /api/ URL (a typo) is a 404.
    @app.errorhandler(ApiError)
    def handle_api_error(err):
        return error(err.code, err.status)

    @app.errorhandler(404)
    def handle_404(_err):
        if request.path.startswith("/api/"):
            return error("not_found", 404)
        return "Page not found", 404

    @app.errorhandler(405)
    def handle_405(_err):
        return error("method_not_allowed", 405)

    @app.errorhandler(413)
    def handle_413(_err):
        return error("file_too_large", 413)

    @app.errorhandler(500)
    def handle_500(_err):
        return error("server_error", 500)

    return app
