import logging
import json

from flask import jsonify, request
from werkzeug.exceptions import HTTPException

logger = logging.getLogger(__name__)


def register_errors(app):

    @app.errorhandler(400)
    def bad_request(e):
        if request.is_json:
            try:
                json.loads(request.get_data(cache=True, as_text=True))
            except (json.JSONDecodeError, UnicodeDecodeError):
                message = "Invalid JSON request body. Send exactly one valid JSON object."
            else:
                message = getattr(e, "description", "") or "The request could not be understood."
        else:
            message = getattr(e, "description", "") or "The request could not be understood."
        return jsonify({"success": False, "error": "Bad request", "message": message}), 400

    @app.errorhandler(401)
    def unauthorized(e):
        return jsonify({"success": False, "error": "Unauthorized", "message": str(e)}), 401

    @app.errorhandler(403)
    def forbidden(e):
        return jsonify({"success": False, "error": "Forbidden", "message": str(e)}), 403

    @app.errorhandler(404)
    def not_found(e):
        return jsonify({"success": False, "error": "Not found", "message": str(e)}), 404

    @app.errorhandler(422)
    def unprocessable(e):
        return jsonify({"success": False, "error": "Unprocessable entity", "message": str(e)}), 422

    @app.errorhandler(429)
    def rate_limit(e):
        return jsonify({"success": False, "error": "Rate limit exceeded", "message": str(e)}), 429

    @app.errorhandler(500)
    def internal_server_error(e):
        return jsonify({"success": False, "error": "Internal server error", "message": str(e)}), 500

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        if isinstance(e, HTTPException):
            return jsonify({"success": False, "error": e.name, "message": str(e)}), e.code
        logger.exception("Unhandled application exception")
        return jsonify({"success": False, "error": "Internal server error", "message": "An unexpected error occurred"}), 500
