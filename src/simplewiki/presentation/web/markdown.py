"""Turn page bodies written in Markdown into safe HTML."""

import mistune

# escape=True turns raw HTML typed into a page into visible text. Never use
# the ready-made mistune.html object: it is created with escape=False, so a
# <script> tag in a page would run in the browser.
# The "table" plugin is needed for Markdown tables: without it, a table is
# shown as plain text with pipe characters instead of a table.
_markdown = mistune.create_markdown(escape=True, plugins=["table"])


def render_markdown(text: str) -> str:
    html = _markdown(text)
    if not isinstance(html, str):
        raise TypeError("The Markdown renderer did not return HTML text.")
    return html
