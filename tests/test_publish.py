import subprocess

import build
import page
import publish
import pytest


def git(folder, *arguments):
    return publish.git(folder, *arguments)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A repository with a private file, and an empty one to push to instead of GitHub."""
    for name in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{name}_NAME", "Test")
        monkeypatch.setenv(f"GIT_{name}_EMAIL", "test@example.com")
    remote, repo = tmp_path / "remote.git", tmp_path / "repo"
    subprocess.run(["git", "init", "--quiet", "--bare", remote], check=True)
    subprocess.run(["git", "init", "--quiet", "--initial-branch=main", repo], check=True)
    git(repo, "remote", "add", "origin", str(remote))
    (repo / "private.jsonl").write_text("secret")
    git(repo, "add", "private.jsonl")
    git(repo, "commit", "--quiet", "-m", "Work in progress")
    return repo


def test_only_the_page_is_published_and_the_old_one_is_replaced(repo, tmp_path):
    file = tmp_path / "index.html"
    for content in (b"first\r\n", b"second\r\n"):
        file.write_bytes(content)
        publish.publish(repo, file)

    remote = tmp_path / "remote.git"
    assert git(remote, "branch", "--format=%(refname:short)") == "gh-pages"
    assert git(remote, "ls-tree", "-r", "--name-only", "gh-pages").split() == [
        ".nojekyll",
        "index.html",
    ]
    assert git(remote, "show", "gh-pages:index.html") == "second"
    assert git(remote, "rev-list", "--count", "gh-pages") == "1"
    # The work in progress is untouched
    assert git(repo, "branch", "--show-current") == "main"
    assert git(repo, "status", "--porcelain") == ""


@pytest.mark.parametrize(
    ("attempts", "answer", "published"),
    [(5, "yes", True), (5, "", False), (5, "no", False), (0, "yes", False)],
)
def test_asks_before_publishing(monkeypatch, tmp_path, attempts, answer, published):
    totals = page.Totals(attempts, [], [], [], [], demo=False)
    monkeypatch.setattr(build, "save_page", lambda: (tmp_path / "index.html", totals))
    monkeypatch.setattr(build, "open_page", lambda path: None)
    monkeypatch.setattr("builtins.input", lambda question: answer)
    calls = []
    monkeypatch.setattr(publish, "publish", lambda *arguments: calls.append(arguments))
    assert publish.main() == (0 if published else 1)
    assert bool(calls) == published
