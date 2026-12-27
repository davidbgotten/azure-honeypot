"""Builds the website and publishes it on GitHub Pages: python website/publish.py

Opens the page first, and asks before anything leaves this computer.
"""

import subprocess
import sys
from pathlib import Path

import build

BRANCH = "gh-pages"
ADDRESS = "https://davidbgotten.github.io/azure-honeypot/"


def git(repo: Path, *arguments: str, text: str | None = None) -> str:
    """Run a git command and return what it printed. Its error messages go to the screen."""
    result = subprocess.run(  # noqa: S603
        ["git", "-C", str(repo), *arguments],  # noqa: S607
        # Bytes, not text: on Windows, Python would turn each line break in text into \r\n, and Git
        # would read the \r as part of a file name
        input=text.encode() if text is not None else None,
        stdout=subprocess.PIPE,
        check=True,
    )
    return result.stdout.decode().strip()


def publish(repo: Path, page: Path) -> None:
    """Replace the gh-pages branch with one commit that contains only this page.

    The commit is made directly in Git's storage. That way the branch you are working on and your
    files are not touched, and no other file can come along by accident.
    """
    # --no-filters keeps the file exactly as it is, also on Windows
    index = git(repo, "hash-object", "-w", "--no-filters", str(page))
    # An empty file with this name tells GitHub to publish the page as it is
    nojekyll = git(repo, "hash-object", "-w", "--stdin", text="")
    files = f"100644 blob {nojekyll}\t.nojekyll\n100644 blob {index}\tindex.html\n"
    tree = git(repo, "mktree", text=files)
    commit = git(repo, "commit-tree", tree, "-m", "Publish statistics page")
    # The commit has no parent, so --force replaces the old page instead of adding to it
    git(repo, "push", "--force", "origin", f"{commit}:refs/heads/{BRANCH}")


def main() -> int:
    page, totals = build.save_page()
    if totals.attempts == 0:
        print("There are no attempts to publish. Run tools/collect.py first.")
        return 1

    build.open_page(page)
    print("Look through the page. Is there a real name, or anything else that is personal?")
    if input("Publish it for everyone to see? Type yes: ").strip().lower() != "yes":
        print("Nothing was published.")
        return 1

    try:
        publish(build.REPO, page)
    except subprocess.CalledProcessError:
        print("ERROR: Git failed, see the message above. Nothing was published.", file=sys.stderr)
        return 1
    print(f"Published. It can take a few minutes before it is visible: {ADDRESS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
