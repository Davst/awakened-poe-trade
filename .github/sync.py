import json
import re
import subprocess
import sys
from pathlib import Path


def git(*args):
    return subprocess.check_output(["git", *args], encoding="utf8").strip()


tag = sys.argv[1]
if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
    sys.exit("Unexpected upstream version")
version = tag[1:] + "-dav.1"
base = git("merge-base", "HEAD", tag)
if base == git("rev-parse", tag + "^{commit}"):
    sys.exit(0)
current = json.loads(git("show", "HEAD:main/package.json"))["version"]
if tuple(map(int, tag[1:].split("."))) <= tuple(map(int, current.split("-")[0].split("."))):
    sys.exit("Refusing non-increasing version")

# Never import changes to the fork's automation.
merge = subprocess.run(["git", "merge", "--no-commit", "--no-ff", tag])
if merge.returncode not in (0, 1) or not Path(".git/MERGE_HEAD").exists():
    sys.exit("Merge failed")
git("restore", "--source=HEAD", "--staged", "--worktree", ".github")
for name in ("main/package.json", "main/package-lock.json"):
    def metadata(ref):
        data = json.loads(git("show", ref + ":" + name))
        if name.endswith("-lock.json"):
            data["packages"][""]["version"] = version
        else:
            if ref == tag and data["version"] != tag[1:]:
                sys.exit("Upstream version mismatch")
            data["repository"]["url"] = "https://github.com/Davst/awakened-poe-trade.git"
        data["version"] = version
        return data

    if metadata("HEAD") != metadata(base):
        sys.exit("Review fork-specific package changes")
    Path(name).write_text(json.dumps(metadata(tag), ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    git("add", name)

index = Path("renderer/src/assets/data/index.ts")
if git("ls-files", "-u", "--", index.as_posix()):
    prefix = "import type { BaseType, DropEntry, Stat, StatOrGroup, StatMatcher, TranslationDict, "
    suffix = " } from './interfaces'"
    conflict = f"<<<<<<< HEAD\n{prefix}DisenchantUniqueItem{suffix}\n=======\n{prefix}Patrons{suffix}\n>>>>>>> {tag}"
    source = index.read_text(encoding="utf8")
    fixed = source.replace(conflict, prefix + "Patrons, DisenchantUniqueItem" + suffix)
    if fixed != source and "<<<<<<<" not in fixed:
        index.write_text(fixed, encoding="utf8")
        git("add", index.as_posix())

if git("ls-files", "-u"):
    sys.exit("Manual merge required")
git("commit", "-m", f"Merge upstream {tag} and prepare fork release {version}")
