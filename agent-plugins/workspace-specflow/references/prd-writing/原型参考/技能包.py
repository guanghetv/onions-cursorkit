"""列出项目内可读的原型参考入口，或从 GitHub 官方归档恢复选中的固定版本。"""
import argparse
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile


ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "上游"


def ready(folder, commit, entry):
    stamp = folder / ".upstream-commit"
    return (folder / entry).is_file() and stamp.is_file() and stamp.read_text().strip() == commit


def install_archive(archive, folder, repo, commit, entry, paths):
    CACHE.mkdir(exist_ok=True)
    directories = {PurePosixPath(path) for path in paths}
    with ZipFile(archive) as bundle, TemporaryDirectory(dir=CACHE, prefix=".install-") as temp:
        if bundle.comment != commit.encode("ascii"):
            raise ValueError(f"{repo} 归档的提交号与清单不符")
        root = f"{repo.split('/')[-1]}-{commit}"
        stage = Path(temp) / "source"
        stage.mkdir()
        for member in bundle.infolist():
            path = PurePosixPath(member.filename)
            if not path.parts or path.parts[0] != root or ".." in path.parts or "\\" in member.filename:
                raise ValueError(f"{repo} 归档内的路径异常")
            if member.is_dir() or stat.S_ISLNK(member.external_attr >> 16):
                continue
            relative = path.relative_to(root)
            if len(relative.parts) > 1 and directories.isdisjoint(relative.parents):
                continue
            target = stage / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(member) as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            if (member.external_attr >> 16) & 0o111:
                target.chmod(0o755)
        if not (stage / entry).is_file():
            raise ValueError(f"{repo}@{commit} 缺少可读入口 {entry}")
        (stage / ".upstream-commit").write_text(commit + "\n", encoding="ascii")
        try:
            stage.rename(folder)
        except OSError:
            if not ready(folder, commit, entry):
                raise


def install(folder, repo, commit, entry, paths):
    if folder.exists():
        if ready(folder, commit, entry):
            return
        raise ValueError(f"已有目录与固定版本或入口不符，请检查 {folder}")
    with TemporaryDirectory() as temp:
        archive = Path(temp) / "upstream.zip"
        subprocess.run(
            ["curl", "--fail", "--location", "--silent", "--show-error", "--http1.1",
             "--retry", "2", "--connect-timeout", "15", "--max-time", "180",
             "--output", str(archive), f"https://codeload.github.com/{repo}/zip/{commit}"],
            check=True,
        )
        install_archive(archive, folder, repo, commit, entry, paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", help="下载本项目缺少的参考包")
    parser.add_argument("names", nargs="*", metavar="包名", help="省略时处理全部参考包")
    args = parser.parse_args()
    lines = (ROOT / "sources.lock").read_text(encoding="utf-8").splitlines()
    rows = [line.split() for line in lines if line.strip() and not line.lstrip().startswith("#")]
    unknown = set(args.names).difference(row[0] for row in rows)
    if unknown:
        parser.error("清单中没有 " + "、".join(sorted(unknown)))
    success = True
    for name, repo, commit, entry, *paths in rows:
        if args.names and name not in args.names:
            continue
        folder = CACHE / f"{repo.replace('/', '--')}@{commit[:12]}"
        try:
            if not ready(folder, commit, entry):
                if not args.install:
                    print(f"{name} ({repo}) 尚未就绪，可用 --install {name} 恢复", file=sys.stderr)
                    success = False
                    continue
                install(folder, repo, commit, entry, paths)
            print(f"{name}\t{folder / entry}", flush=True)
        except (OSError, ValueError, BadZipFile, subprocess.CalledProcessError) as error:
            print(f"{name} ({repo}) {error}", file=sys.stderr)
            success = False
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
