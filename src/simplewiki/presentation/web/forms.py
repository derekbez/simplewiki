"""Web forms.

Flask-WTF's ``CSRFProtect`` (set up in ``app.py``) checks the CSRF token on
every POST request, so these forms are plain WTForms classes and each
template adds the token with ``csrf_token()``.
"""

from wtforms import (
    Form,
    HiddenField,
    SelectChoice,
    SelectField,
    StringField,
    TextAreaField,
)
from wtforms.validators import InputRequired


class AddPageForm(Form):
    title = StringField("Title", render_kw={"required": True})
    body = TextAreaField("Text")
    tags = StringField("Tags (separate with commas)")


class EditPageForm(Form):
    body = TextAreaField("Text")
    tags = StringField("Tags (separate with commas)")
    summary = StringField("Summary")
    author = StringField("Author")
    status = SelectField(
        "Status",
        choices=[
            SelectChoice("draft", "Draft"),
            SelectChoice("published", "Published"),
        ],
    )
    expected_updated = HiddenField(validators=[InputRequired()])


class RenamePageForm(Form):
    title = StringField("New title", render_kw={"required": True})


def split_tags(text: str) -> list[str]:
    """Split a comma-separated tags field. Blanks are removed later."""
    return text.split(",")


def clean_text(text: str) -> str:
    """Browsers send text box line breaks as CRLF; pages use LF."""
    return text.replace("\r\n", "\n")
