import json
import shutil
import subprocess
import sys
from pathlib import Path

RECONCILE = Path(__file__).parent.parent / "lib" / "reconcile.py"


def run(tmp_path, plan, files):
    files_dir = tmp_path / "files"
    root = tmp_path / "root"
    for rel, content in files.items():
        p = files_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
    root.mkdir(exist_ok=True)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(json.dumps(plan))
    subprocess.run(
        [sys.executable, str(RECONCILE), "--files", str(files_dir),
         "--plan", str(plan_path), "--root", str(root)],
        check=True,
    )
    return root


def base_plan(**kw):
    plan = {"repo": "t", "managed": [], "scaffold": [], "retired": [],
            "unmanaged": [], "executable": []}
    plan.update(kw)
    return plan


def test_managed_file_is_written(tmp_path):
    root = run(tmp_path, base_plan(managed=[".gitignore"]), {".gitignore": "a\n"})
    assert (root / ".gitignore").read_text() == "a\n"


def test_managed_file_overwrites_local_edit(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / ".gitignore").write_text("hand edited\n")
    run(tmp_path, base_plan(managed=[".gitignore"]), {".gitignore": "a\n"})
    assert (root / ".gitignore").read_text() == "a\n"


def test_managed_path_absent_from_files_is_deleted(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "Dockerfile").write_text("stale\n")
    run(tmp_path, base_plan(managed=["Dockerfile"]), {})
    assert not (root / "Dockerfile").exists()


def test_scaffold_file_is_written_when_absent(tmp_path):
    root = run(tmp_path, base_plan(scaffold=["cmd/main.go"]), {"cmd/main.go": "package main\n"})
    assert (root / "cmd" / "main.go").read_text() == "package main\n"


def test_scaffold_file_is_left_alone_when_present(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "cmd").mkdir()
    (root / "cmd" / "main.go").write_text("mine\n")
    run(tmp_path, base_plan(scaffold=["cmd/main.go"]), {"cmd/main.go": "package main\n"})
    assert (root / "cmd" / "main.go").read_text() == "mine\n"


def test_retired_file_is_deleted(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "old.yml").write_text("x\n")
    run(tmp_path, base_plan(retired=["old.yml"]), {})
    assert not (root / "old.yml").exists()


def test_retired_tree_takes_hand_written_files_with_it(tmp_path):
    root = tmp_path / "root"
    (root / "argocd" / "overlays" / "dev").mkdir(parents=True)
    (root / "argocd" / "overlays" / "dev" / "values.yaml").write_text("mine\n")
    (root / "keep.txt").write_text("keep\n")
    run(tmp_path, base_plan(retiredTrees=["argocd"]), {})
    assert not (root / "argocd").exists()
    assert (root / "keep.txt").read_text() == "keep\n"


def test_retired_tree_that_is_absent_is_not_a_change(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    plan_path = tmp_path / "plan.json"
    files_dir = tmp_path / "files"
    files_dir.mkdir()
    plan_path.write_text(json.dumps(base_plan(retiredTrees=["argocd"])))
    out = subprocess.run(
        [sys.executable, str(RECONCILE), "--files", str(files_dir),
         "--plan", str(plan_path), "--root", str(root)],
        check=True, capture_output=True, text=True,
    )
    assert "0 change(s)" in out.stdout


# A tree is retired before anything is written, so a path that moved out of a
# gated-off directory in the same release is not deleted after being written.
def test_retired_tree_runs_before_managed_writes(tmp_path):
    root = tmp_path / "root"
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "stale.md").write_text("old\n")
    run(tmp_path, base_plan(retiredTrees=["docs"], managed=["docs/book.toml"]),
        {"docs/book.toml": "new\n"})
    assert (root / "docs" / "book.toml").read_text() == "new\n"
    assert not (root / "docs" / "stale.md").exists()


# reconcile.py never reads plan["unmanaged"] — plan.nix drops those paths before
# the plan is written. So this covers the reconcile half only: a rendered file the
# plan does not classify is not copied out. The unmanaged classification itself is
# covered by testUnmanagedPathLeavesManagedList and golden-base's render-customized.
def test_unclassified_file_is_not_written(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "Dockerfile").write_text("mine\n")
    run(tmp_path, base_plan(), {"Dockerfile": "generated\n"})
    assert (root / "Dockerfile").read_text() == "mine\n"


def test_executable_path_lands_0755_and_others_0644(tmp_path):
    root = run(
        tmp_path,
        base_plan(managed=["scripts/next.sh", "README.md"], executable=["scripts/next.sh"]),
        {"scripts/next.sh": "#!/bin/sh\n", "README.md": "hi\n"},
    )
    assert (root / "scripts" / "next.sh").stat().st_mode & 0o777 == 0o755
    assert (root / "README.md").stat().st_mode & 0o777 == 0o644


def test_wrong_mode_is_corrected_when_content_already_matches(tmp_path):
    plan = base_plan(managed=["scripts/next.sh"], executable=["scripts/next.sh"])
    files = {"scripts/next.sh": "#!/bin/sh\n"}
    root = run(tmp_path, plan, files)
    (root / "scripts" / "next.sh").chmod(0o644)
    run(tmp_path, plan, files)
    assert (root / "scripts" / "next.sh").stat().st_mode & 0o777 == 0o755


def test_dropping_a_path_from_executable_takes_the_bit_back(tmp_path):
    files = {"scripts/next.sh": "#!/bin/sh\n"}
    run(tmp_path, base_plan(managed=["scripts/next.sh"], executable=["scripts/next.sh"]), files)
    root = run(tmp_path, base_plan(managed=["scripts/next.sh"]), files)
    assert (root / "scripts" / "next.sh").stat().st_mode & 0o777 == 0o644


def test_second_run_changes_nothing(tmp_path):
    plan = base_plan(managed=[".gitignore"], scaffold=["cmd/main.go"])
    files = {".gitignore": "a\n", "cmd/main.go": "package main\n"}
    root = run(tmp_path, plan, files)
    before = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    run(tmp_path, plan, files)
    after = {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert before == after


MARKER = "# ===== yours below ====="


def merge_plan(when_unmarked="fail"):
    return base_plan(merge=[{"path": "justfile", "marker": MARKER, "whenUnmarked": when_unmarked}])


def run_raw(tmp_path, plan, files):
    files_dir = tmp_path / "files"
    for rel, content in files.items():
        p = files_dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
    files_dir.mkdir(exist_ok=True)
    (tmp_path / "root").mkdir(exist_ok=True)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(json.dumps(plan))
    return subprocess.run(
        [sys.executable, str(RECONCILE), "--files", str(files_dir),
         "--plan", str(plan_path), "--root", str(tmp_path / "root")],
        capture_output=True, text=True,
    )


def test_merge_file_is_seeded_when_absent(tmp_path):
    rendered = f"import? 'a'\n{MARKER}\n"
    root = run(tmp_path, merge_plan(), {"justfile": rendered})
    assert (root / "justfile").read_text() == rendered


def test_merge_keeps_lines_below_the_marker(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "justfile").write_text(f"old head\n{MARKER}\n\nmine:\n    echo hi\n")
    run(tmp_path, merge_plan(), {"justfile": f"new head\n{MARKER}\n"})
    assert (root / "justfile").read_text() == f"new head\n{MARKER}\n\nmine:\n    echo hi\n"


def test_merge_unmarked_file_fails_before_anything_is_written(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "justfile").write_text("hand written\n")
    plan = merge_plan()
    plan["managed"] = [".gitignore"]
    out = run_raw(tmp_path, plan, {"justfile": f"head\n{MARKER}\n", ".gitignore": "a\n"})
    assert out.returncode != 0
    assert "has no marker line" in out.stderr
    assert (root / "justfile").read_text() == "hand written\n"
    assert not (root / ".gitignore").exists()


def test_merge_unmarked_file_is_replaced_when_group_reseeds(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "justfile").write_text("fully managed, old release\n")
    run(tmp_path, merge_plan("reseed"), {"justfile": f"head\n{MARKER}\n"})
    assert (root / "justfile").read_text() == f"head\n{MARKER}\n"


def test_merge_file_absent_from_render_is_left_alone(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    (root / "justfile").write_text(f"head\n{MARKER}\nmine\n")
    run(tmp_path, merge_plan(), {})
    assert (root / "justfile").read_text() == f"head\n{MARKER}\nmine\n"


def test_merge_second_run_changes_nothing(tmp_path):
    files = {"justfile": f"head\n{MARKER}\n"}
    root = run(tmp_path, merge_plan(), files)
    with (root / "justfile").open("a") as f:
        f.write("\nmine:\n    echo hi\n")
    out = run_raw(tmp_path, merge_plan(), files)
    assert out.returncode == 0
    assert "0 change(s)" in out.stdout


def seed_plan():
    return base_plan(seed=[{"root": "docs/src", "paths": ["docs/src/a.md", "docs/src/b.md"]}])


SEED_FILES = {"docs/src/a.md": "a\n", "docs/src/b.md": "b\n"}


def test_seed_tree_is_written_when_root_is_absent(tmp_path):
    root = run(tmp_path, seed_plan(), SEED_FILES)
    assert (root / "docs/src/a.md").read_text() == "a\n"
    assert (root / "docs/src/b.md").read_text() == "b\n"


def test_seed_tree_keeps_a_deleted_file_deleted(tmp_path):
    root = run(tmp_path, seed_plan(), SEED_FILES)
    (root / "docs/src/b.md").unlink()
    (root / "docs/src/a.md").write_text("edited\n")
    out = run_raw(tmp_path, seed_plan(), SEED_FILES)
    assert "0 change(s)" in out.stdout
    assert not (root / "docs/src/b.md").exists()
    assert (root / "docs/src/a.md").read_text() == "edited\n"


def test_seed_tree_is_written_again_when_root_is_deleted(tmp_path):
    root = run(tmp_path, seed_plan(), SEED_FILES)
    shutil.rmtree(root / "docs/src")
    run(tmp_path, seed_plan(), SEED_FILES)
    assert (root / "docs/src/b.md").read_text() == "b\n"


def test_seed_tree_root_present_from_an_earlier_scaffold_is_left_alone(tmp_path):
    root = tmp_path / "root"
    (root / "docs/src").mkdir(parents=True)
    (root / "docs/src/renamed.md").write_text("mine\n")
    run(tmp_path, seed_plan(), SEED_FILES)
    assert sorted(p.name for p in (root / "docs/src").iterdir()) == ["renamed.md"]
