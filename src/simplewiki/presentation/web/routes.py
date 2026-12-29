"""Web addresses and what each one does.

Every route turns the request into one ``WikiService`` call and shows the
result. Forms that change something use POST and, on success, redirect with
status 303 so pressing Refresh does not submit the form again.
"""

from datetime import UTC, datetime
from typing import Any, cast

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask.typing import ResponseReturnValue
from flask_wtf.csrf import CSRFError

from simplewiki.application.dtos import LoadedPage, PageListing, SaveResult
from simplewiki.application.errors import EmptySearchError, PageChangedError
from simplewiki.application.wiki_service import WikiService
from simplewiki.domain.exceptions import (
    DuplicatePageError,
    InvalidPageIdError,
    InvalidTitleError,
    PageNotFoundError,
)

from .forms import AddPageForm, EditPageForm, RenamePageForm, clean_text, split_tags
from .markdown import render_markdown

blueprint = Blueprint("wiki", __name__)

CONFLICT_MESSAGE = (
    "This page was changed somewhere else after you opened it, so your changes "
    "were not saved. Copy your text, reload the page, and make your changes again."
)
_MONTHS = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)


@blueprint.get("/")
def home() -> ResponseReturnValue:
    listing = _service().list_pages()
    return _render("home.html", listing=listing)


@blueprint.get("/page/<path:page_id>")
def read_page(page_id: str) -> ResponseReturnValue:
    loaded = _load(page_id)
    standard_id = str(loaded.page.page_id)
    if page_id != standard_id:
        return redirect(url_for(".read_page", page_id=standard_id))
    candidates = tuple(
        (summary.page_id, summary.title) for summary in _service().list_pages().pages
    )
    return _render(
        "page.html",
        loaded=loaded,
        body_html=render_markdown(
            loaded.page.body, source_page_id=loaded.page.page_id, pages=candidates
        ),
        backlinks=_service().get_backlinks(standard_id),
        current_page_id=standard_id,
    )


@blueprint.get("/links/dead")
def dead_links() -> ResponseReturnValue:
    return _render("links_dead.html", entries=_service().find_dead_links())


@blueprint.get("/search")
def search() -> ResponseReturnValue:
    query = request.args.get("q", "")
    try:
        matches = _service().search_pages(query)
    except EmptySearchError as error:
        return _render(
            "search.html", 400, matches=(), message=str(error), search_query=query
        )
    message = "" if matches else f'No pages match "{query.strip()}".'
    return _render("search.html", matches=matches, message=message, search_query=query)


@blueprint.route("/new", methods=["GET", "POST"])
def new_page() -> ResponseReturnValue:
    if request.method == "GET":
        return _render(
            "new.html", form=AddPageForm(data={"title": request.args.get("title", "")})
        )

    form = AddPageForm(request.form)
    if not form.validate():
        return _render("new.html", 400, form=form)
    title = form.title.data or ""
    try:
        page_id = _service().add_page(
            title,
            clean_text(form.body.data or ""),
            tags=split_tags(form.tags.data or ""),
        )
    except InvalidTitleError as error:
        return _render("new.html", 400, form=form, error=str(error))
    except DuplicatePageError as error:
        return _render("new.html", 409, form=form, error=str(error))
    flash(f'Added "{title.strip()}".')
    return redirect(url_for(".read_page", page_id=str(page_id)), 303)


@blueprint.route("/edit/<path:page_id>", methods=["GET", "POST"])
def edit_page(page_id: str) -> ResponseReturnValue:
    loaded = _load(page_id)
    page = loaded.page
    standard_id = str(page.page_id)

    def show_form(
        form: EditPageForm, status: int = 200, error: str = ""
    ) -> ResponseReturnValue:
        return _render(
            "edit.html",
            status,
            form=form,
            error=error,
            loaded=loaded,
            current_page_id=standard_id,
        )

    if request.method == "GET":
        return show_form(
            EditPageForm(
                data={
                    "body": page.body,
                    "tags": ", ".join(page.meta.tags),
                    "summary": page.meta.summary,
                    "author": page.meta.author,
                    "status": page.meta.status,
                    "expected_updated": page.meta.updated.isoformat(),
                }
            )
        )

    form = EditPageForm(request.form)
    if not form.validate():
        return show_form(form, 400)
    try:
        expected_updated = datetime.fromisoformat(form.expected_updated.data or "")
    except ValueError:
        abort(400)
    try:
        result = _service().update_page(
            standard_id,
            clean_text(form.body.data or ""),
            expected_updated,
            tags=split_tags(form.tags.data or ""),
            summary=(form.summary.data or "").strip(),
            author=(form.author.data or "").strip(),
            status=form.status.data,
        )
    except PageChangedError:
        return show_form(form, 409, CONFLICT_MESSAGE)
    except PageNotFoundError:
        abort(404)
    flash("Saved." if result is SaveResult.SAVED else "No changes made.")
    return redirect(url_for(".read_page", page_id=standard_id), 303)


@blueprint.route("/rename/<path:page_id>", methods=["GET", "POST"])
def rename_page(page_id: str) -> ResponseReturnValue:
    loaded = _load(page_id)
    old_title = loaded.page.meta.title
    standard_id = str(loaded.page.page_id)

    def show_form(
        form: RenamePageForm, status: int = 200, error: str = ""
    ) -> ResponseReturnValue:
        return _render(
            "rename.html",
            status,
            form=form,
            error=error,
            loaded=loaded,
            current_page_id=standard_id,
        )

    if request.method == "GET":
        return show_form(RenamePageForm(data={"title": old_title}))

    form = RenamePageForm(request.form)
    if not form.validate():
        return show_form(form, 400)
    new_title = form.title.data or ""
    try:
        new_id = _service().rename_page(standard_id, new_title)
    except InvalidTitleError as error:
        return show_form(form, 400, str(error))
    except DuplicatePageError as error:
        return show_form(form, 409, str(error))
    except PageNotFoundError:
        abort(404)
    flash(f'Renamed "{old_title}" to "{new_title.strip()}".')
    return redirect(url_for(".read_page", page_id=str(new_id)), 303)


@blueprint.get("/delete/<path:page_id>")
def confirm_delete(page_id: str) -> ResponseReturnValue:
    loaded = _load(page_id)
    return _render(
        "delete.html", loaded=loaded, current_page_id=str(loaded.page.page_id)
    )


@blueprint.post("/delete/<path:page_id>")
def delete_page(page_id: str) -> ResponseReturnValue:
    loaded = _load(page_id)
    try:
        _service().delete_page(str(loaded.page.page_id))
    except PageNotFoundError:
        abort(404)
    flash(f'Moved "{loaded.page.meta.title}" to the trash.')
    return redirect(url_for(".home"), 303)


class _UnreadablePageError(Exception):
    """Raised when a page file exists but is not valid UTF-8."""


@blueprint.app_errorhandler(CSRFError)
def csrf_error(error: Exception) -> ResponseReturnValue:
    return _render(
        "error.html",
        400,
        heading="This form has expired",
        message="This form has expired. Go back, reload the page and try again.",
    )


@blueprint.app_errorhandler(400)
def bad_request(error: Exception) -> ResponseReturnValue:
    return _render(
        "error.html",
        400,
        heading="Bad request",
        message=(
            "That request could not be understood. Go back, reload the page "
            "and try again."
        ),
    )


@blueprint.app_errorhandler(_UnreadablePageError)
def unreadable_page(error: _UnreadablePageError) -> ResponseReturnValue:
    return _render(
        "error.html",
        422,
        heading="Page cannot be opened",
        message=(
            "This file is not valid UTF-8, so SimpleWiki cannot open it. "
            "Open it in a text editor and save it as UTF-8."
        ),
    )


@blueprint.app_errorhandler(404)
def not_found(error: Exception) -> ResponseReturnValue:
    return _render(
        "error.html",
        404,
        heading="Page not found",
        message="There is no page at this address.",
        show_search=True,
    )


@blueprint.app_errorhandler(413)
def too_large(error: Exception) -> ResponseReturnValue:
    return _render(
        "error.html",
        413,
        heading="Too large",
        message="That submission is too large.",
    )


@blueprint.app_errorhandler(500)
def server_error(error: Exception) -> ResponseReturnValue:
    # Flask has already written the traceback to the terminal with Python's
    # logging module. The page list is not loaded, in case it caused the error.
    return _render(
        "error.html",
        500,
        load_pages=False,
        heading="Something went wrong",
        message=(
            "Something went wrong. The details have been written to the terminal "
            "where SimpleWiki is running."
        ),
    )


@blueprint.app_template_filter("page_time")
def format_page_time(moment: datetime) -> str:
    """Show a time as, for example, "4 Dec 2026, 12:00 UTC"."""
    utc = moment.astimezone(UTC)
    return f"{utc.day} {_MONTHS[utc.month - 1]} {utc.year}, {utc:%H:%M} UTC"


def _service() -> WikiService:
    return cast(WikiService, current_app.extensions["wiki_service"])


def _load(page_id: str) -> LoadedPage:
    try:
        return _service().get_page(page_id)
    except (InvalidPageIdError, PageNotFoundError):
        abort(404)
    except UnicodeDecodeError:
        raise _UnreadablePageError() from None


def _render(
    template: str,
    status: int = 200,
    *,
    listing: PageListing | None = None,
    load_pages: bool = True,
    **context: Any,
) -> ResponseReturnValue:
    """Render a template with the page list for the navigation panel."""
    if listing is None and load_pages:
        listing = _service().list_pages()
    nav_pages = listing.pages if listing is not None else None
    return render_template(template, listing=listing, nav_pages=nav_pages, **context), (
        status
    )
