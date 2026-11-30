"""WorkPay Connect - application entry point."""
from flask import Flask, g, render_template, send_from_directory

import db
import security
from config import ROOT, Config
from routes import admin, assistant, auth, compliance, main, payments


def create_app(overrides=None):
    app = Flask(__name__, template_folder=str(ROOT / "frontend" / "templates"),
                static_folder=str(ROOT / "frontend" / "static"))
    app.config.from_object(Config)
    app.config.update(overrides or {})

    app.before_request(security.load_user)
    app.before_request(security.check_csrf)
    app.teardown_request(db.finish)
    app.jinja_env.globals["csrf_token"] = security.csrf_token
    app.jinja_env.filters["money"] = lambda v: f"KES {float(v or 0):,.2f}"

    for module in (main, auth, compliance, payments, assistant, admin):
        app.register_blueprint(module.bp)

    @app.route("/images/<path:filename>")
    def images(filename):
        return send_from_directory(ROOT / "images", filename)

    def error_page(error):
        return render_template("error.html", error=error), error.code

    for code in (400, 403, 404, 413):
        app.register_error_handler(code, error_page)

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; "
            "style-src 'self' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com; "
            "font-src 'self' https://cdnjs.cloudflare.com; img-src 'self' data:; "
            "frame-ancestors 'none'; form-action 'self'")
        if g.get("user"):
            response.headers["Cache-Control"] = "no-store"
        return response

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])
