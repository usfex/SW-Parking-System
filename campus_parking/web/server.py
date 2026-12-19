"""The Flask application: login, security checks and page routing."""

import hmac
import os
import secrets
from pathlib import Path

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for

from .. import APP_NAME
from ..application import Application
from ..demo_data import DEMO_ACCOUNTS, DEMO_PASSWORD, has_demo_accounts, load_demo_data
from ..models import AuthorizationError, ParkingError, StorageError, UserRole
from ..services.base import Clock
from ..services.security import PasswordHasher
from .pages import PAGES, WebPage

_PAGES = {page.slug: page for page in PAGES}
_SIGN_UP_ROLES = {role.name: role for role in (UserRole.STUDENT, UserRole.EMPLOYEE)}


def load_secret_key(path: Path) -> str:
    """Return the key that signs login cookies, creating it once so logins survive a restart."""
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return path.read_text()
    key = secrets.token_hex(32)
    with os.fdopen(descriptor, "w") as file:
        file.write(key)
    return key


def create_website(
    database: Path,
    secret_key: str,
    *,
    demo: bool = True,
    https_only: bool = False,
    clock: Clock | None = None,
    hasher: PasswordHasher | None = None,
) -> Flask:
    options = {"hasher": hasher, **({"clock": clock} if clock else {})}

    def open_application() -> Application:
        """Each request has its own connection and session, so users never share state."""
        return Application(database, **options)

    if demo:
        app = open_application()
        if app.is_new:
            load_demo_data(app)
        app.close()

    site = Flask(__name__)
    site.config.update(
        SECRET_KEY=secret_key,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=https_only,
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    _add_request_handling(site, open_application)
    _add_public_routes(site)
    _add_page_routes(site)
    return site


def _add_request_handling(site: Flask, open_application) -> None:
    @site.before_request
    def prepare():
        if request.endpoint == "static":
            return
        if request.method == "POST":
            sent = request.form.get("csrf", "")
            if not hmac.compare_digest(sent.encode(), session.get("csrf", "").encode()) or not sent:
                abort(400, "This form has expired. Go back, refresh the page and try again.")
        g.parking = open_application()
        if "user_id" in session and not g.parking.accounts.resume(session["user_id"]):
            session.clear()

    @site.teardown_request
    def finish(_error):
        parking = g.pop("parking", None)
        if parking:
            parking.close()

    @site.context_processor
    def shared_values():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        parking = g.get("parking")
        user = parking.session.user if parking and parking.session.is_active else None
        return {
            "app_name": APP_NAME,
            "csrf": session["csrf"],
            "user": user,
            "menu": [p for p in PAGES if user and _may_open(user, p)],
            "today": parking.clock().date() if parking else None,
        }

    @site.after_request
    def protect(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    @site.errorhandler(400)
    @site.errorhandler(403)
    @site.errorhandler(404)
    @site.errorhandler(500)
    def show_error(error):
        return render_template("error.html", text=error.description), error.code

    @site.errorhandler(AuthorizationError)
    def show_forbidden(error):
        return render_template("error.html", text=str(error)), 403

    @site.errorhandler(StorageError)
    def show_storage_problem(error):
        return render_template("error.html", text=str(error)), 503


def _add_public_routes(site: Flask) -> None:
    @site.get("/")
    def home():
        if g.parking.session.is_active:
            user = g.parking.session.user
            return redirect(url_for("show", slug=next(p.slug for p in PAGES if _may_open(user, p))))
        return _login_page()

    @site.post("/login")
    def login():
        try:
            user = g.parking.accounts.login(
                request.form.get("email", ""), request.form.get("password", "")
            )
        except ParkingError as error:
            flash(str(error), "bad")
            return _login_page(), 400
        session.clear()
        session["user_id"] = user.user_id
        return redirect(url_for("home"))

    @site.post("/logout")
    def logout():
        session.clear()
        return redirect(url_for("home"))

    @site.route("/sign-up", methods=["GET", "POST"])
    def sign_up():
        status = 200
        if request.method == "POST":
            form = request.form
            try:
                g.parking.accounts.create_account(
                    _SIGN_UP_ROLES.get(form.get("role", "")),
                    form.get("name", ""),
                    form.get("university_id", ""),
                    form.get("email", ""),
                    form.get("password", ""),
                    form.get("repeated", ""),
                )
            except ParkingError as error:
                flash(str(error), "bad")
                status = 400
            else:
                flash("Your account is ready. Log in to continue.", "good")
                return redirect(url_for("home"))
        areas = g.parking.areas.list_areas()
        roles = {name: role.value for name, role in _SIGN_UP_ROLES.items()}
        return render_template("sign_up.html", parking=areas, roles=roles), status

    @site.route("/guest", methods=["GET", "POST"])
    def guest():
        status = 200
        if request.method == "POST":
            try:
                permit = g.parking.guests.create_permit(
                    request.form.get("plate", ""), request.form.get("area")
                )
            except StorageError:
                raise
            except ParkingError as error:
                flash(str(error), "bad")
                status = 400
            else:
                area = g.parking.areas.names()[permit.area_id]
                flash(
                    f"{permit.permit_id} is your permit number. {permit.plate_number} can enter "
                    f"{area} once today, {permit.expiry_date}.",
                    "allowed",
                )
                return redirect(url_for("guest"))
        choices = {a.area_id: f"{a.name} ({n} free)" for a, n in g.parking.guests.open_areas()}
        areas = g.parking.areas.list_areas()
        return render_template("guest.html", parking=areas, areas=choices), status

    def _login_page() -> str:
        demo = DEMO_ACCOUNTS if has_demo_accounts(g.parking) else ()
        return render_template(
            "login.html",
            parking=g.parking.areas.list_areas(),
            demo_accounts=demo,
            demo_password=DEMO_PASSWORD,
        )


def _add_page_routes(site: Flask) -> None:
    @site.get("/<slug>")
    def show(slug: str):
        page = _find(slug)
        if not g.parking.session.is_active:
            return redirect(url_for("home"))
        return _render(page)

    @site.post("/<slug>/<command>")
    def run(slug: str, command: str):
        page = _find(slug)
        if not g.parking.session.is_active:
            return redirect(url_for("home"))
        if command not in page.commands:
            abort(404)
        try:
            message = page.commands[command](g.parking, request.form)
        except (AuthorizationError, StorageError):
            raise
        except ParkingError as error:
            flash(str(error), "bad")
            return _render(page), 400  # The form keeps what the user typed.
        flash(message.text, message.kind)
        return redirect(url_for("show", slug=slug))


def _find(slug: str) -> WebPage:
    if slug not in _PAGES:
        abort(404)
    return _PAGES[slug]


def _may_open(user, page: WebPage) -> bool:
    return page.action is None or user.can(page.action)


def _render(page: WebPage) -> str:
    if not _may_open(g.parking.session.user, page):
        abort(403, "Your account cannot open this page.")
    return render_template(f"{page.slug}.html", page=page, **page.load(g.parking))
