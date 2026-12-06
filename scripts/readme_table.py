import re
import subprocess
import sys
from collections import defaultdict
from pathlib import PurePosixPath

LANGUAGES = {
    ".c": "C",
    ".cpp": "C++",
    ".dart": "Dart",
    ".go": "Go",
    ".java": "Java",
    ".py": "Python",
    ".rs": "Rust",
    ".ts": "TypeScript",
}
SECTIONS = {"algorithms": "Algorithms", "data-structures": "Data structures"}
START = "<!-- implementations:start -->"
END = "<!-- implementations:end -->"


def tracked_files() -> list[PurePosixPath]:
    output = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return [PurePosixPath(line) for line in output.splitlines()]


def stems(files: list[PurePosixPath]) -> dict[PurePosixPath, set[str]]:
    found = defaultdict(set)
    for path in files:
        if path.suffix in LANGUAGES and path.suffix != ".rs":
            found[path.parent].add(path.stem)
    return found


def implementations(
    files: list[PurePosixPath],
) -> dict[tuple[str, PurePosixPath, str], set[str]]:
    directory_stems = stems(files)
    crates = {path.parent for path in files if path.name == "Cargo.toml"}
    table = defaultdict(set)
    for path in files:
        if path.parts[0] not in SECTIONS or path.suffix not in LANGUAGES:
            continue
        directory, stem = path.parent, path.stem
        crate = next((c for c in crates if directory.is_relative_to(c)), None)
        if crate is not None:
            directory = crate.parent
            candidates = directory_stems[directory]
            if len(candidates) != 1:
                sys.exit(
                    f"{path}: cannot tell which structure crate {crate} implements"
                )
            (stem,) = candidates
        table[(path.parts[0], directory, stem)].add(LANGUAGES[path.suffix])
    return table


def title(stem: str) -> str:
    words = re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", stem).split()
    words = [word if word.isupper() else word.lower() for word in words]
    return " ".join([words[0][0].upper() + words[0][1:], *words[1:]])


def render(files: list[PurePosixPath]) -> str:
    table = implementations(files)
    repeated = defaultdict(int)
    for _, _, stem in table:
        repeated[stem] += 1
    languages = sorted(set(LANGUAGES.values()))
    lines = []
    for section, heading in SECTIONS.items():
        rows = []
        for (part, directory, stem), present in table.items():
            if part != section:
                continue
            name = title(stem)
            if repeated[stem] > 1:
                name += f" ({directory.name})"
            marks = ["✓" if language in present else "" for language in languages]
            rows.append(
                (name, f"| [{name}]({directory}) | " + " | ".join(marks) + " |")
            )
        lines += [
            f"### {heading}",
            "",
            "| Name | " + " | ".join(languages) + " |",
            "| --- |" + " :---: |" * len(languages),
            *(row for _, row in sorted(rows)),
            "",
        ]
    return "\n".join(lines)


def main() -> None:
    with open("README.md", encoding="utf-8") as file:
        readme = file.read()
    before, rest = readme.split(START, 1)
    _, after = rest.split(END, 1)
    block = f"{START}\n{render(tracked_files())}{END}"
    with open("README.md", "w", encoding="utf-8") as file:
        file.write(before + block + after)


if __name__ == "__main__":
    main()
