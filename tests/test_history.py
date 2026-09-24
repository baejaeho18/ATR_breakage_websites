from atr_corpus.history import blame_file, first_add_commits, pickaxe_first_add

from .conftest import git


def make_repo(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    f = repo / "filters" / "list.txt"
    f.parent.mkdir()
    shas = []

    def commit(content, msg):
        f.write_text(content)
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", msg)
        shas.append(git(repo, "rev-parse", "HEAD").strip())

    commit("! header\n@@||a.com^$script,domain=x.com\n", "#1 x.com")
    commit("! header\n@@||b.com^$script,domain=y.com\n@@||a.com^$script,domain=x.com\n", "#2 y.com")
    commit("! header v2\n@@||b.com^$script,domain=y.com\n@@||a.com^$script,domain=x.com\n", "header")
    return repo, shas


def test_blame_and_first_add(tmp_path):
    repo, shas = make_repo(tmp_path)
    lines = blame_file(repo, "HEAD", "filters/list.txt")
    assert lines[1] == shas[2]
    assert lines[2] == shas[1]
    assert lines[3] == shas[0]  # moved down a line, still attributed to its first commit
    rules = ["@@||a.com^$script,domain=x.com", "@@||b.com^$script,domain=y.com"]
    found = first_add_commits(repo, ["filters"], rules)
    assert found == {rules[0]: shas[0], rules[1]: shas[1]}
    for r in rules:  # same answer as git log -S
        assert pickaxe_first_add(repo, ["filters"], r) == found[r]
