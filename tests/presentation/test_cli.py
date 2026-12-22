import pytest
from typer.testing import CliRunner

from simplewiki.application.wiki_service import WikiService
from simplewiki.presentation.cli.app import create_cli

runner = CliRunner()


def test_add_and_view(service: WikiService) -> None:
    cli = create_cli(service)
    added = runner.invoke(cli, ["add", "Flowers and Trees", "--content", " My notes. "])
    assert added.exit_code == 0
    assert added.stdout == 'Added "Flowers and Trees" (flowers-and-trees).\n'
    assert added.stderr == ""

    viewed = runner.invoke(cli, ["view", "FLOWERS-AND-TREES"])
    assert viewed.exit_code == 0
    assert viewed.stdout == "Flowers and Trees\n My notes. \n"
    assert viewed.stderr == ""


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (
            ["add", "!!!"],
            'The title "!!!" cannot be used: '
            "it must contain at least one letter a-z or digit 0-9.",
        ),
        (
            ["add", "Flowers-And-Trees"],
            'A page with the ID "flowers-and-trees" already exists. '
            "Choose a different title.",
        ),
        (
            ["view", " Bad ID "],
            '" Bad ID " is not a valid page ID. '
            'Page IDs look like "flowers-and-trees" or "nature/composting".',
        ),
        (["view", "Missing"], 'No page with the ID "missing" was found.'),
    ],
)
def test_expected_errors(service: WikiService, args: list[str], message: str) -> None:
    service.add_page("Flowers and Trees")
    result = runner.invoke(create_cli(service), args)
    assert result.exit_code == 1
    assert result.stdout == ""
    assert result.stderr == message + "\n"


def test_bad_usage_does_not_prepare_wiki(service: WikiService) -> None:
    def unexpected_prepare() -> None:
        pytest.fail("The wiki should not be created for help or invalid usage.")

    cli = create_cli(service, prepare_wiki=unexpected_prepare)
    help_result = runner.invoke(cli, ["add", "--help"])
    assert help_result.exit_code == 0
    assert "Create a page." in help_result.stdout

    result = runner.invoke(cli, ["add"])
    assert result.exit_code == 2
    assert result.stdout == ""
    assert "Missing argument" in result.stderr
