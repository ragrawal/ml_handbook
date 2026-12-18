"""Writes down what is said in a voice file, with the time of each phrase (macOS, on-device).

Run from the repo root:

    uv run --group animations python tools/transcribe.py bert/01-why-text-needs-vectors 1

The audio never leaves this Mac: the Swift helper stops if it cannot recognise speech on the device.
The text is a rough machine transcript. Use it to find where each part of the script starts, not
as the script. The result is also written to `build/video/<video>/transcripts/<scene>.txt`.
"""

import subprocess
from pathlib import Path
from typing import Annotated

import typer
from build_video import ROOT, find_scenes, find_voice, load_config, pick

SWIFT = ROOT / "tools/transcribe.swift"
BINARY = ROOT / "build/tools/transcribe"
PAUSE = 0.6  # a gap this long between two words starts a new phrase

app = typer.Typer(add_completion=False, help=__doc__)


def compile_helper() -> Path:
    """Compiles the Swift helper if it is missing or older than its source.

    Returns:
        The path of the compiled helper.

    Raises:
        typer.Exit: If it does not compile.
    """
    if BINARY.is_file() and BINARY.stat().st_mtime > SWIFT.stat().st_mtime:
        return BINARY
    BINARY.parent.mkdir(parents=True, exist_ok=True)
    made = subprocess.run(["swiftc", "-O", str(SWIFT), "-o", str(BINARY)], capture_output=True, text=True)
    if made.returncode != 0:
        typer.echo(made.stderr[-1500:], err=True)
        raise typer.Exit(1)
    return BINARY


def phrases(rows: list[tuple[float, float, str]]) -> list[tuple[float, float, str]]:
    """Joins words into phrases, cutting wherever the speaker paused.

    Args:
        rows: Start, end and text of each word.

    Returns:
        Start, end and text of each phrase.
    """
    out: list[tuple[float, float, str]] = []
    for start, end, word in rows:
        if out and start - out[-1][1] < PAUSE:
            out[-1] = (out[-1][0], end, f"{out[-1][2]} {word}")
        else:
            out.append((start, end, word))
    return out


@app.command()
def main(
    video: Annotated[str, typer.Argument(help="Path below scenes/, e.g. bert/01-why-text-needs-vectors")],
    scene: Annotated[str, typer.Argument(help="Scene number or name, e.g. 1 or 01_pain")],
) -> None:
    """Prints the phrases of one scene's voice file with start and end seconds.

    Args:
        video: Path of the video below `scenes/`.
        scene: The scene whose voice file to read.

    Raises:
        typer.BadParameter: If the scene has no voice file.
        typer.Exit: If the helper fails.
    """
    cfg = load_config(video)
    sc = pick(find_scenes(cfg), scene)
    voice = find_voice(cfg, sc.name)
    if voice is None:
        raise typer.BadParameter(f"no voice file for {sc.name} in {cfg.resources / 'voice'}")
    done = subprocess.run([str(compile_helper()), str(voice)], capture_output=True, text=True)
    if done.returncode != 0:
        typer.echo(done.stderr.strip(), err=True)
        raise typer.Exit(1)
    every = [(float(a), float(b), w) for a, b, w in (line.split("\t") for line in done.stdout.splitlines())]
    rows = [r for r in every if r[1] > r[0]]  # the recogniser can add an empty word at 0 s
    lines = [f"[{a:5.1f} - {b:5.1f}]  {text}" for a, b, text in phrases(rows)]
    out = cfg.build / "transcripts" / f"{sc.name}.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    typer.echo(f"{voice.name}: {rows[-1][1]:.1f}s of speech\n" + "\n".join(lines))


if __name__ == "__main__":
    app()
