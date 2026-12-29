from datetime import timedelta
from pathlib import Path

import pytest
from conftest import FakeClock, FakePageRepository
from typer.testing import CliRunner

from simplewiki.application.dtos import PageProblem, UnopenableFile
from simplewiki.application.wiki_service import WikiService
from simplewiki.domain.page import WikiPage
from simplewiki.domain.page_id import PageId
from simplewiki.presentation.cli.app import create_cli
from simplewiki.presentation.cli.editor import EditorError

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


def test_list_empty_wiki(service: WikiService) -> None:
    result = runner.invoke(create_cli(service), ["list"])
    assert result.exit_code == 0
    assert result.stdout == "No pages found.\n"
    assert result.stderr == ""


def test_list_shows_warnings_unopenable_files_and_fix_note(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    composting = WikiPage.new("Composting", "Notes", clock.time, "nature")
    flowers = WikiPage.new("Flowers and Trees", "Notes", clock.time)
    garden = WikiPage.new("Garden ideas", "Plain text", clock.time, "nature")
    repository.add(flowers)
    repository.add(composting)
    repository.add(garden)
    repository.set_problems(composting.page_id, (PageProblem("slug-mismatch"),))
    repository.set_problems(garden.page_id, (PageProblem("no-frontmatter"),))
    repository.unopenable.extend(
        [
            UnopenableFile(
                "My Notes.md", "invalid-name", 'Rename it to "my-notes.md".'
            ),
            UnopenableFile(
                "a/b/page.md",
                "too-deep",
                "Pages can only be one folder deep. "
                'Move it into "pages" or a section folder.',
            ),
        ]
    )

    result = runner.invoke(create_cli(service), ["list"])
    assert result.exit_code == 0
    assert result.stderr == ""
    assert result.stdout == (
        "Composting  (nature/composting)\n"
        "    Warning: The slug in the frontmatter does not match the file name. "
        "The file name is used.\n"
        "Flowers and Trees  (flowers-and-trees)\n"
        "Garden ideas  (nature/garden-ideas)\n"
        "    Warning: This page has no frontmatter, so default values are shown.\n"
        "\n"
        "Files that cannot be opened:\n"
        '    My Notes.md: Rename it to "my-notes.md".\n'
        "    a/b/page.md: Pages can only be one folder deep. "
        'Move it into "pages" or a section folder.\n'
        "\n"
        '2 pages have problems. To fix one, run "wiki edit <page-id>" and save it.\n'
    )


def test_list_singular_problem_note(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page = WikiPage.new("Garden ideas", "Plain text", clock.time)
    repository.add(page)
    repository.set_problems(page.page_id, (PageProblem("no-frontmatter"),))

    result = runner.invoke(create_cli(service), ["list"])
    assert result.exit_code == 0
    assert (
        '1 page has problems. To fix it, run "wiki edit <page-id>" and save it.\n'
        in result.stdout
    )


def test_view_prints_warnings_to_stderr_without_changing_stdout(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page = WikiPage.new("Garden ideas", "Plain text", clock.time, "nature")
    repository.add(page)
    repository.set_problems(
        page.page_id,
        (PageProblem("missing-fields", "title, tags"), PageProblem("slug-mismatch")),
    )

    result = runner.invoke(create_cli(service), ["view", "nature/garden-ideas"])
    assert result.exit_code == 0
    assert result.stdout == "Garden ideas\nPlain text\n"
    assert result.stderr == (
        "Warning: Some frontmatter fields are missing or invalid: title, tags. "
        "Default values are shown.\n"
        "Warning: The slug in the frontmatter does not match the file name. "
        "The file name is used.\n"
    )


def test_search_command(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    page = WikiPage.new(
        "Garden Ideas", "Compost helps flowers grow.", clock.time, "nature"
    )
    repository.add(page)
    repository.set_problems(page.page_id, (PageProblem("no-frontmatter"),))
    service.add_page("Flowers and Trees", "Notes about flowers.")

    found = runner.invoke(create_cli(service), ["search", "flowers"])
    assert found.exit_code == 0
    assert found.stderr == ""
    assert found.stdout == (
        "Flowers and Trees  (flowers-and-trees)\nGarden Ideas  (nature/garden-ideas)\n"
    )

    missing = runner.invoke(create_cli(service), ["search", "volcano"])
    assert missing.exit_code == 0
    assert missing.stderr == ""
    assert missing.stdout == 'No pages match "volcano".\n'

    empty = runner.invoke(create_cli(service), ["search", "   "])
    assert empty.exit_code == 1
    assert empty.stdout == ""
    assert empty.stderr == "Type some text to search for.\n"


def test_home_prints_path_without_preparing_wiki(
    service: WikiService, tmp_path: Path
) -> None:
    def unexpected_prepare() -> None:
        pytest.fail("wiki home should not create the wiki folder.")

    wiki_home = tmp_path / "my-wiki"
    cli = create_cli(service, wiki_home=wiki_home, prepare_wiki=unexpected_prepare)
    result = runner.invoke(cli, ["home"])
    assert result.exit_code == 0
    assert result.stderr == ""
    assert result.stdout == f"{wiki_home}\n"


def test_edit_success_and_no_changes(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    service.add_page("Flowers", "Original body")
    seen_text: list[str] = []

    def fake_editor(text: str, _command: list[str]) -> str:
        seen_text.append(text)
        return "Edited body"

    cli = create_cli(service, find_editor=lambda: ["fake"], run_editor=fake_editor)
    clock.time += timedelta(minutes=1)
    saved = runner.invoke(cli, ["edit", "flowers"])
    assert saved.exit_code == 0
    assert saved.stderr == ""
    assert saved.stdout == 'Saved "Flowers" (flowers).\n'
    assert seen_text == ["Original body"]
    assert repository.get(PageId("flowers")).page.body == "Edited body"

    unchanged_cli = create_cli(
        service, find_editor=lambda: ["fake"], run_editor=lambda text, _cmd: text
    )
    unchanged = runner.invoke(unchanged_cli, ["edit", "flowers"])
    assert unchanged.exit_code == 0
    assert unchanged.stderr == ""
    assert unchanged.stdout == "No changes made.\n"


def test_edit_no_editor_and_editor_errors(service: WikiService) -> None:
    service.add_page("Flowers", "Body")

    no_editor_cli = create_cli(service, find_editor=lambda: None)
    no_editor = runner.invoke(no_editor_cli, ["edit", "flowers"])
    assert no_editor.exit_code == 1
    assert no_editor.stdout == ""
    assert no_editor.stderr == (
        "No text editor is set up. Set the EDITOR environment variable, for example:\n"
        '    PowerShell:  $env:EDITOR = "code --wait"\n'
        "    macOS/Linux: export EDITOR=nano\n"
    )

    failing_cli = create_cli(
        service, find_editor=lambda: ["fake"], run_editor=lambda _t, _c: None
    )
    failed = runner.invoke(failing_cli, ["edit", "flowers"])
    assert failed.exit_code == 1
    assert failed.stdout == ""
    assert (
        failed.stderr
        == "The editor closed with an error, so the page was not changed.\n"
    )

    def missing_editor(_text: str, _command: list[str]) -> str | None:
        raise EditorError('Could not find the text editor "missing-ed".')

    missing_cli = create_cli(
        service, find_editor=lambda: ["missing-ed"], run_editor=missing_editor
    )
    missing = runner.invoke(missing_cli, ["edit", "flowers"])
    assert missing.exit_code == 1
    assert 'Could not find the text editor "missing-ed".' in missing.stderr


def test_edit_conflict_saves_rescue_copy(
    service: WikiService,
    repository: FakePageRepository,
    clock: FakeClock,
    tmp_path: Path,
) -> None:
    page_id = service.add_page("Flowers", "Original")
    rescue_file = tmp_path / "rescue.md"

    def conflicting_editor(_text: str, _command: list[str]) -> str:
        clock.time += timedelta(minutes=1)
        repository.update(
            repository.get(page_id).page.with_body("Concurrent edit", clock.time)
        )
        return "My edited text"

    def fake_rescue(text: str) -> Path:
        rescue_file.write_text(text, encoding="utf-8")
        return rescue_file

    cli = create_cli(
        service,
        find_editor=lambda: ["fake"],
        run_editor=conflicting_editor,
        rescue_copy=fake_rescue,
    )
    result = runner.invoke(cli, ["edit", "flowers"])
    assert result.exit_code == 1
    assert result.stdout == ""
    assert result.stderr == (
        "The page was changed by something else while you were editing, "
        f"so your changes were not saved. Your text is in {rescue_file}.\n"
    )
    assert rescue_file.read_text(encoding="utf-8") == "My edited text"
    assert repository.get(page_id).page.body == "Concurrent edit"


def test_rename_command(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Composting", "Notes", clock.time, "nature"))
    service.add_page("Existing", "Keep")

    cli = create_cli(service)
    renamed = runner.invoke(cli, ["rename", "nature/composting", "Home Composting"])
    assert renamed.exit_code == 0
    assert renamed.stderr == ""
    assert renamed.stdout == (
        'Renamed "Composting" (nature/composting) '
        'to "Home Composting" (nature/home-composting).\n'
    )

    bad_title = runner.invoke(cli, ["rename", "existing", "!!!"])
    assert bad_title.exit_code == 1
    assert "cannot be used" in bad_title.stderr

    service.add_page("Another", "Body")
    duplicate = runner.invoke(cli, ["rename", "another", "Existing"])
    assert duplicate.exit_code == 1
    assert 'A page with the ID "existing" already exists.' in duplicate.stderr


def test_delete_command_confirmation_and_yes_flag(
    service: WikiService, repository: FakePageRepository
) -> None:
    service.add_page("Flowers", "Notes")
    cli = create_cli(service)

    cancelled = runner.invoke(cli, ["delete", "flowers"], input="n\n")
    assert cancelled.exit_code == 0
    assert cancelled.stderr == ""
    assert cancelled.stdout == (
        'Move "Flowers" (flowers) to the trash? [y/N] Nothing was deleted.\n'
    )
    assert repository.get(PageId("flowers")).page.meta.title == "Flowers"

    other_input = runner.invoke(cli, ["delete", "flowers"], input="maybe\n")
    assert other_input.exit_code == 0
    assert "Nothing was deleted." in other_input.stdout

    confirmed = runner.invoke(cli, ["delete", "flowers"], input="yes\n")
    assert confirmed.exit_code == 0
    assert confirmed.stderr == ""
    assert (
        'Moved "Flowers" (flowers) to ' in confirmed.stdout
        and "To restore it, move the file back into the pages folder.\n"
        in confirmed.stdout
    )
    assert repository.list_pages().pages == ()

    service.add_page("Trees", "Notes")
    skipped = runner.invoke(cli, ["delete", "trees", "--yes"])
    assert skipped.exit_code == 0
    assert "to the trash? [y/N]" not in skipped.stdout
    assert 'Moved "Trees" (trees) to ' in skipped.stdout
    assert repository.list_pages().pages == ()


def test_home_option_is_shown_in_help(service: WikiService) -> None:
    result = runner.invoke(create_cli(service), ["--help"])
    assert result.exit_code == 0
    assert "--home" in result.stdout


def test_home_option_uses_chosen_folder_for_the_run(
    service: WikiService, tmp_path: Path
) -> None:
    chosen = tmp_path / "my-wiki"
    default_home = tmp_path / "default-wiki"
    chosen_service = WikiService(FakePageRepository(), FakeClock())
    prepared: list[Path] = []
    default_prepared: list[bool] = []

    cli = create_cli(
        service,
        wiki_home=default_home,
        prepare_wiki=lambda: default_prepared.append(True),
        service_for_home=lambda home: chosen_service,
        prepare_wiki_for_home=prepared.append,
    )

    added = runner.invoke(
        cli, ["--home", str(chosen), "add", "Flowers", "--content", "Notes"]
    )
    assert added.exit_code == 0
    assert added.stdout == 'Added "Flowers" (flowers).\n'
    assert added.stderr == ""
    assert prepared == [chosen]
    assert default_prepared == []
    assert [page.page_id for page in chosen_service.list_pages().pages] == [
        PageId("flowers")
    ]
    assert service.list_pages().pages == ()

    home = runner.invoke(cli, ["--home", str(chosen), "home"])
    assert home.exit_code == 0
    assert home.stdout == f"{chosen}\n"
    assert prepared == [chosen]

    listed = runner.invoke(cli, ["--home", str(chosen), "list"])
    assert listed.exit_code == 0
    assert listed.stdout == "Flowers  (flowers)\n"
    assert prepared == [chosen, chosen]

    default_home_result = runner.invoke(cli, ["home"])
    assert default_home_result.exit_code == 0
    assert default_home_result.stdout == f"{default_home}\n"
    assert default_prepared == []


def test_home_option_without_factory_fails(
    service: WikiService, tmp_path: Path
) -> None:
    result = runner.invoke(
        create_cli(service), ["--home", str(tmp_path / "chosen"), "add", "Flowers"]
    )
    assert result.exit_code == 1
    assert result.stdout == ""
    assert result.stderr == "The --home option is not configured.\n"
    assert service.list_pages().pages == ()


def test_home_option_rejects_blank_folder(service: WikiService) -> None:
    result = runner.invoke(create_cli(service), ["--home", "   ", "add", "Flowers"])
    assert result.exit_code == 1
    assert result.stdout == ""
    assert result.stderr == "The --home folder must not be empty.\n"


def test_home_set_saves_absolute_folder(service: WikiService, tmp_path: Path) -> None:
    saved: list[Path] = []
    cli = create_cli(service, wiki_home=tmp_path / "old-wiki", set_home=saved.append)
    target = tmp_path / "my-wiki"
    result = runner.invoke(cli, ["home", "--set", str(target)])
    assert result.exit_code == 0
    assert result.stdout == f"Wiki folder set to {target}.\n"
    assert result.stderr == ""
    assert saved == [target]


def test_home_set_without_factory_fails(service: WikiService, tmp_path: Path) -> None:
    result = runner.invoke(
        create_cli(service), ["home", "--set", str(tmp_path / "my-wiki")]
    )
    assert result.exit_code == 1
    assert result.stdout == ""
    assert result.stderr == "Setting the wiki folder is not configured.\n"


def test_home_set_rejects_blank_folder(service: WikiService) -> None:
    result = runner.invoke(
        create_cli(service, set_home=lambda _path: None), ["home", "--set", "   "]
    )
    assert result.exit_code == 1
    assert result.stdout == ""
    assert result.stderr == "The --set folder must not be empty.\n"


def test_links_shows_outgoing_links_and_backlinks(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Composting", "", clock.time, "nature"))
    repository.add(WikiPage.new("composting", "", clock.time, "projects"))
    repository.add(
        WikiPage.new(
            "Flowers",
            "See [[nature/composting]], [[Flowers]], [[Missing]] and [[Composting]].",
            clock.time,
        )
    )
    repository.add(WikiPage.new("Garden", "See [[Flowers]].", clock.time))

    result = runner.invoke(create_cli(service), ["links", "flowers"])
    assert result.exit_code == 0
    assert result.stdout == (
        'Links from "Flowers" (flowers):\n'
        "  [[nature/composting]] -> found (nature/composting)\n"
        "  [[Flowers]] -> (self)\n"
        "  [[Missing]] -> dead\n"
        "  [[Composting]] -> ambiguous (nature/composting, projects/composting)\n"
        'Backlinks to "Flowers" (flowers):\n'
        "  Garden  (garden)\n"
    )
    assert result.stderr == ""


def test_links_shows_no_links_message(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Flowers", "No links.", clock.time))

    result = runner.invoke(create_cli(service), ["links", "flowers"])
    assert result.exit_code == 0
    assert result.stdout == (
        'Links from "Flowers" (flowers):\n'
        "  No outgoing links.\n"
        'Backlinks to "Flowers" (flowers):\n'
        "  No backlinks.\n"
    )


def test_links_dead_lists_dead_and_ambiguous_and_exits_zero(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Composting", "", clock.time, "nature"))
    repository.add(WikiPage.new("composting", "", clock.time, "projects"))
    repository.add(
        WikiPage.new(
            "Notes", "See [[Composting]], [[Missing]] and [[Notes]].", clock.time
        )
    )

    result = runner.invoke(create_cli(service), ["links", "--dead"])
    assert result.exit_code == 0
    assert result.stdout == (
        "Dead and ambiguous links:\n"
        "  Notes (notes):\n"
        "    [[Composting]] -> ambiguous (nature/composting, projects/composting)\n"
        "    [[Missing]] -> dead\n"
    )
    assert result.stderr == ""


def test_links_dead_with_no_broken_links(
    service: WikiService, repository: FakePageRepository, clock: FakeClock
) -> None:
    repository.add(WikiPage.new("Flowers", "", clock.time))
    repository.add(WikiPage.new("Notes", "See [[Flowers]].", clock.time))

    result = runner.invoke(create_cli(service), ["links", "--dead"])
    assert result.exit_code == 0
    assert result.stdout == "No dead or ambiguous links.\n"


def test_links_requires_page_id_or_dead(service: WikiService) -> None:
    result = runner.invoke(create_cli(service), ["links"])
    assert result.exit_code == 1
    assert result.stdout == ""
    assert result.stderr == "Give a page ID, or use --dead to list dead links.\n"


def test_links_rejects_page_id_with_dead(service: WikiService) -> None:
    result = runner.invoke(create_cli(service), ["links", "flowers", "--dead"])
    assert result.exit_code == 1
    assert result.stderr == "Use either a page ID or --dead, not both.\n"


def test_links_unknown_page(service: WikiService) -> None:
    result = runner.invoke(create_cli(service), ["links", "missing"])
    assert result.exit_code == 1
    assert result.stderr == 'No page with the ID "missing" was found.\n'


def test_home_set_reports_save_error(service: WikiService, tmp_path: Path) -> None:
    def failing_set_home(_path: Path) -> None:
        raise OSError("disk is full")

    result = runner.invoke(
        create_cli(service, set_home=failing_set_home),
        ["home", "--set", str(tmp_path / "my-wiki")],
    )
    assert result.exit_code == 1
    assert result.stdout == ""
    assert result.stderr == "Could not set the wiki folder: disk is full\n"
