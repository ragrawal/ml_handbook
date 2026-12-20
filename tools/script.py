"""Read a video's `script.md`: print what you say, the animation cues, or both together as blocks.

A script has `## Scene N: title` headings. A scene is cut into blocks with `### Block N: title`
headings. In a block, lines that start with `@manim` (plus the lines indented under them) are
animation cues: what the viewer sees. Lines that start with `@note` are side notes for whoever
builds the scene: they are not shown. Every other line is spoken text. The cues and notes of a
block go with the words of that block. A scene with no block headings is one block.

Run from the repo root:

    uv run python tools/script.py blocks bert/01-why-text-needs-vectors 2
    uv run python tools/script.py spoken bert/01-why-text-needs-vectors 2
    uv run python tools/script.py cues bert/01-why-text-needs-vectors 2

`script.md` is the source of truth. The scene files are made from it. Each `self.block()` line in a
scene file carries a stamp, `[cues 3f2a9c1e words 1b2c3d4e]`, a short fingerprint of the cues and of
the words of that block when the code was written. Two more commands use it:

    uv run python tools/script.py status bert/01-why-text-needs-vectors      # what is out of date
    uv run python tools/script.py stamp bert/01-why-text-needs-vectors 2     # after you updated scene 2's code
"""

import hashlib
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated

import typer

ROOT = Path(__file__).resolve().parent.parent
SCENE = re.compile(r"^## Scene (\d+):")
REMOVED_SCENE = re.compile(r"^## Removed scene (\d+):")
BLOCK = re.compile(r"^### (.*)$")
CUE = "@manim"
NOTE = "@note"
WORDS_PER_MINUTE = 145
BLOCK_CALL = re.compile(r"^(\s*)self\.block\(\)(?:\s*#\s*(.*))?$")
STAMP = re.compile(r"\[cues ([0-9a-f]{8}) words ([0-9a-f]{8})\]")

app = typer.Typer(add_completion=False, help=__doc__)


@dataclass
class Block:
    """One part of a scene: the cues and the words that go with them.

    Attributes:
        title: The text of the `### Block N: ...` heading, or "" for a scene with no blocks.
        spoken: The spoken lines (blank lines between paragraphs kept).
        cues: The animation cues, each one a single string without the `@manim` tag.
        notes: The side notes, each one a single string without the `@note` tag.
    """

    title: str = ""
    spoken: list[str] = field(default_factory=list)
    cues: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        """The spoken text, with blank lines around it removed."""
        return re.sub(r"\n{3,}", "\n\n", "\n".join(self.spoken)).strip()

    @property
    def stamp(self) -> str:
        """A fingerprint of the cues and notes (what is drawn) and of the words (what is said)."""

        def digest(parts: list[str]) -> str:
            return hashlib.sha1(" ".join(" ".join(p.split()) for p in parts).encode()).hexdigest()[:8]

        return f"[cues {digest([*self.cues, *('@note ' + n for n in self.notes)])} words {digest([self.text])}]"

    @property
    def name(self) -> str:
        """The block title without its `Block N:` prefix."""
        return re.sub(r"^Block \d+:\s*", "", self.title)

    @property
    def seconds(self) -> float:
        """About how long the spoken text takes to say."""
        return len(self.text.split()) * 60 / WORDS_PER_MINUTE


def parse(text: str) -> dict[int, list[Block]]:
    """Splits a script into scenes, and each scene into blocks.

    Args:
        text: The content of a `script.md`.

    Returns:
        The blocks of each scene, by scene number. Lines before the first scene, and under
        any other `##` heading, are left out. Text before the first `###` heading of a scene
        forms a block with an empty title.
    """
    scenes: dict[int, list[Block]] = {}
    blocks: list[Block] | None = None
    in_cue = False
    last: list[str] = []
    for line in text.splitlines():
        scene = SCENE.match(line)
        block = BLOCK.match(line)
        if scene:
            blocks = scenes.setdefault(int(scene.group(1)), [Block()])
            in_cue = False
        elif block and blocks is not None:
            blocks.append(Block(title=block.group(1).strip()))
            in_cue = False
        elif line.startswith("#"):
            blocks = None
        elif blocks is not None:
            current = blocks[-1]
            if line.startswith((CUE, NOTE)):
                target = current.cues if line.startswith(CUE) else current.notes
                target.append(line.split(maxsplit=1)[1].strip() if " " in line else "")
                in_cue = True
                last = target
            elif in_cue and line.startswith("  "):
                last[-1] += " " + line.strip()
            else:
                in_cue = False
                current.spoken.append(line)
    return {n: [b for b in bs if b.title or b.cues or b.notes or b.text] for n, bs in scenes.items()}


def load(video: str, scene: int | None) -> dict[int, list[Block]]:
    """Reads `resources/video/<video>/script.md` and parses the wanted scenes.

    Args:
        video: Path of the video, for example `bert/01-why-text-needs-vectors`.
        scene: A scene number, or None for all scenes.

    Returns:
        The blocks of each wanted scene.

    Raises:
        typer.BadParameter: If the script or the scene does not exist.
    """
    path = ROOT / "resources/video" / video / "script.md"
    if not path.is_file():
        raise typer.BadParameter(f"missing {path.relative_to(ROOT)}")
    scenes = parse(path.read_text())
    if scene is not None:
        if scene not in scenes:
            raise typer.BadParameter(f"no scene {scene}; have {', '.join(map(str, scenes))}")
        scenes = {scene: scenes[scene]}
    return scenes


VIDEO_ARG = Annotated[str, typer.Argument(help="Path below scenes/, e.g. bert/01-why-text-needs-vectors")]
SCENE_ARG = Annotated[int | None, typer.Argument(help="Scene number; leave out for all scenes")]


@app.command()
def blocks(video: VIDEO_ARG, scene: SCENE_ARG = None) -> None:
    """Prints each block: its cues, then the words that go with them, and about how long they take.

    Args:
        video: Path of the video.
        scene: A scene number, or None for all scenes.
    """
    for n, bs in load(video, scene).items():
        for i, b in enumerate(bs, 1):
            name = b.title or f"Block {i}"
            typer.echo(f"=== scene {n}, {name} ({len(b.text.split())} words, about {b.seconds:.0f} s)")
            typer.echo("CUES:" if b.cues else "CUES: (none: the picture stays as it is)")
            for cue in b.cues:
                typer.echo(f"- {cue}")
            for note in b.notes:
                typer.echo(f"NOTE (not shown): {note}")
            typer.echo(f"STAMP: {b.stamp}")
            typer.echo(f"SAY:\n{b.text}\n")


@app.command()
def spoken(video: VIDEO_ARG, scene: SCENE_ARG = None) -> None:
    """Prints the text you say, without the animation cues and the block headings.

    Args:
        video: Path of the video.
        scene: A scene number, or None for all scenes.
    """
    for n, bs in load(video, scene).items():
        text = "\n\n".join(b.text for b in bs if b.text)
        typer.echo(f"--- scene {n} ({len(text.split())} words) ---\n{text}\n" if scene is None else text)


@app.command()
def cues(video: VIDEO_ARG, scene: SCENE_ARG = None) -> None:
    """Prints the animation cues of each scene, one per line.

    Args:
        video: Path of the video.
        scene: A scene number, or None for all scenes.
    """
    for n, bs in load(video, scene).items():
        found = [c for b in bs for c in b.cues]
        typer.echo(f"--- scene {n}: {len(found)} cues ---")
        for cue in found:
            typer.echo(f"- {cue}")


def scene_file(video: str, number: int) -> Path | None:
    """Finds the scene file `sNN_*.py` of a scene.

    Args:
        video: Path of the video.
        number: The scene number.

    Returns:
        The file, or None if there is none.
    """
    found = sorted((ROOT / "scenes" / video).glob(f"s{number:02d}_*.py"))
    return found[0] if found else None


def code_blocks(path: Path) -> list[tuple[int, str]]:
    """Lists the `self.block()` lines of a scene file.

    Args:
        path: The scene file.

    Returns:
        For each call, its line index and the text of its comment ("" if none).
    """
    out: list[tuple[int, str]] = []
    for i, line in enumerate(path.read_text().splitlines()):
        found = BLOCK_CALL.match(line)
        if found:
            out.append((i, found.group(2) or ""))
    return out


@app.command()
def status(video: VIDEO_ARG) -> None:
    """Shows which scene files no longer match `script.md`. Exits with 1 if anything is out of date.

    One line per block: `ok`, `STALE` (the cues changed: redraw the block), `WORDS` (only the words changed: the
    picture is fine but the timing and the recording may not be), `UNSTAMPED` (never checked against the script),
    `MISSING` (the script has the block, the code does not) or `EXTRA` (the code has a block the script does not).

    Args:
        video: Path of the video.

    Raises:
        typer.Exit: With code 1 if anything is not `ok`.
    """
    scenes = load(video, None)
    sync_file = ROOT / "resources/video" / video / "video.toml"
    synced = tomllib.loads(sync_file.read_text()).get("sync", {}) if sync_file.is_file() else {}
    bad = 0
    for n, bs in scenes.items():
        path = scene_file(video, n)
        if path is None:
            typer.echo(f"scene {n}: NO FILE (write s{n:02d}_<name>.py)")
            bad += 1
            continue
        marks = code_blocks(path)
        if not marks:
            typer.echo(
                f"scene {n} ({path.name}): UNMARKED, no self.block() calls. Compare with the script by hand, then add them"
            )
            bad += 1
            continue
        for i in range(max(len(bs), len(marks))):
            if i >= len(marks):
                state = f"MISSING, add `self.block()  # Block {i + 1}: {bs[i].name} {bs[i].stamp}`"
            elif i >= len(bs):
                state = (
                    "EXTRA, the script has no such block (ask the user: add a cue to the script, or delete the code)"
                )
            else:
                found = STAMP.search(marks[i][1])
                if found is None:
                    state = f"UNSTAMPED, compare with the script, then run `stamp`; now {bs[i].stamp}"
                else:
                    now = STAMP.search(bs[i].stamp)
                    assert now is not None
                    state = (
                        "ok"
                        if found.groups() == now.groups()
                        else "STALE"
                        if found.group(1) != now.group(1)
                        else "WORDS"
                    )
            bad += state != "ok"
            typer.echo(f"scene {n} block {i + 1}: {state}")
        key = path.name.removesuffix(".py").removeprefix(f"s{n:02d}_")
        entry = next((v for k, v in synced.items() if k.startswith(f"{n:02d}_")), None)
        if entry is not None and len(entry) != len(bs):
            typer.echo(
                f"scene {n}: [sync] has {len(entry)} times but the script has {len(bs)} blocks ({key}): run polish-video"
            )
            bad += 1
    typer.echo("everything matches the script" if not bad else f"{bad} thing(s) out of date")
    raise typer.Exit(1 if bad else 0)


@app.command()
def stamp(video: VIDEO_ARG, scene: Annotated[int, typer.Argument(help="Scene number")]) -> None:
    """Writes the current stamp of each block into the `self.block()` lines of a scene file.

    Run it after you changed the scene's code to match the script, and not before.

    Args:
        video: Path of the video.
        scene: The scene number.

    Raises:
        typer.BadParameter: If the scene has no file, or the file has more `self.block()` calls than the script has blocks.
    """
    bs = load(video, scene)[scene]
    path = scene_file(video, scene)
    if path is None:
        raise typer.BadParameter(f"no scene file for scene {scene}")
    marks = code_blocks(path)
    if len(marks) > len(bs):
        raise typer.BadParameter(
            f"{path.name} has {len(marks)} self.block() calls, the script has only {len(bs)} blocks"
        )
    lines = path.read_text().splitlines()
    for i, ((at, _), b) in enumerate(zip(marks, bs, strict=False), 1):
        indent = BLOCK_CALL.match(lines[at])
        assert indent is not None
        lines[at] = f"{indent.group(1)}self.block()  # Block {i}: {b.name} {b.stamp}"
    path.write_text("\n".join(lines) + "\n")
    if len(marks) < len(bs):
        typer.echo(f"warning: the script has {len(bs)} blocks, the code only {len(marks)}: add the rest")
    typer.echo(f"stamped {len(marks)} blocks in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    app()
