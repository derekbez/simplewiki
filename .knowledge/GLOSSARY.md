# Glossary

Short explanations of the terms used in the SimpleWiki documents, in
alphabetical order.

**Adapter.** Code that connects the program to something outside it, such
as files, a terminal or a web browser. `FilesystemPageRepository` is an
adapter that stores pages as files.

**Application layer.** The part of the code that holds the use cases: the
things a user can do, such as "add a page". See
[ARCHITECTURE.md](./ARCHITECTURE.md).

**Atomic write.** Saving a file by writing a complete temporary copy first,
then swapping it into place in one step. If the computer crashes, you have
either the old file or the new one, never half of each.

**Bounded context.** An area of a product with its own vocabulary and rules.
SimpleWiki has one, called Wiki.

**CI (continuous integration).** A service (GitHub Actions, for this
project) that automatically runs the tests and checks on every change pushed
to GitHub.

**Composition root.** The one place where the program is put together:
`bootstrap.py` creates the real adapters and passes them to the use cases.

**CSRF (cross-site request forgery).** An attack where another website
tricks your browser into submitting a form to your wiki. A CSRF token is a
secret value in each form that the other website cannot know, so such
submissions are rejected.

**DTO (data transfer object).** A simple object that only carries data
between layers, such as `PageSummary` (a page ID and a title).

**Dependency injection.** Giving an object the things it needs (for example,
giving `WikiService` a repository) instead of letting it create them itself.
This makes it easy to give it fakes in tests.

**Domain layer.** The part of the code that holds the core rules about
pages, such as how slugs are made. It does not use files, the clock or any
libraries.

**Exit code.** A number a command returns when it finishes. `0` means
success; any other number means something went wrong.

**Fake.** A simple stand-in used in tests, such as `FakePageRepository`,
which keeps pages in memory instead of in files.

**Formatter.** A tool that rewrites code into a consistent layout. This
project uses Ruff.

**Frontmatter.** The block of YAML between two `---` lines at the top of a
page file. It holds the page's details, such as its title and tags.

**Immutable.** Cannot be changed after it is created. To "change" an
immutable page, you create a new one with the new values.

**Infrastructure layer.** The part of the code that talks to the outside
world, such as the filesystem and the clock.

**LAN (local area network).** The network in your home or office, for
example the devices on your home Wi-Fi.

**Linter.** A tool that finds likely mistakes in code without running it.
This project uses Ruff.

**Localhost / `127.0.0.1`.** An address that always means "this computer".
A server listening on `127.0.0.1` cannot be reached from any other device.

**Lock file.** `uv.lock`: a list of the exact version of every library, so
everyone gets the same versions.

**Markdown.** A simple way of formatting text with ordinary characters, for
example `# Heading` and `*emphasis*`.

**Page ID.** The name that identifies one page: its slug, or its section and
slug, such as `nature/composting`.

**Port.** A description, in code, of a capability that a use case needs,
without saying how it is done. For example, `PageRepository` describes
"store and find pages". Adapters provide the real implementation. In Python,
ports are written as `typing.Protocol` classes.

**Presentation layer.** The part of the code that talks to the user: the
command line and the web interface.

**Pull request.** A request on GitHub to merge a branch into `main`. Others
can review it, and CI checks it.

**Section.** A folder that groups related pages, such as `nature`.

**Slug.** A short, web-safe version of a title, using only lower-case
letters, digits and hyphens. "Flowers and Trees" becomes
`flowers-and-trees`.

**Slice.** A small piece of work, small enough for one pull request, with
clear "done when" checks. Each phase is split into slices.

**Standard output and standard error (stdout, stderr).** Two separate
streams a command can print to. Normal results go to standard output;
errors and warnings go to standard error.

**Type checker.** A tool that checks that values of the right type are used
in the right places, without running the code. This project uses mypy.

**Use case.** One thing a user can do with the program, such as "rename a
page". Each is a method on `WikiService`.

**UTC (Coordinated Universal Time).** The world's standard time, with no
summer time changes. SimpleWiki stores all times in UTC.

**Value object.** A small immutable object defined by its values, such as a
`PageId`. Two value objects with the same values are equal.

**Vertical slice.** A feature built through every layer, from the user
interface down to storage, so it works end to end.

**YAML.** A text format for structured data, used for frontmatter and
settings files.
