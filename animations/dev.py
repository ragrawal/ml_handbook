"""Live preview for Manim scenes: re-render on every save and replay in a small window.

Usage:
    poe preview Tokenizer
    poe preview Tokenizer --from-animation 4
"""

import subprocess
from pathlib import Path

import typer
from watchfiles import watch

HERE = Path(__file__).parent
SCENES = HERE / "tokenizer.py"
app = typer.Typer(add_completion=False)


def render(scene: str, quality: str, from_animation: int | None) -> Path | None:
    """Renders a scene with Manim and returns the path of the video, or None on error.

    Manim caches every finished animation on disk, so only animations whose code or
    starting state changed are drawn again.

    Args:
        scene: Name of the Scene class in tokenizer.py.
        quality: Manim quality flag letter: l (480p), m (720p), h (1080p) or k (4K).
        from_animation: Skip the animations before this number (they are fast-forwarded).

    Returns:
        Path of the rendered mp4, or None if Manim failed.
    """
    cmd = [
        "manim",
        "render",
        f"-q{quality}",
        "--config_file",
        str(HERE / "manim.cfg"),
        "--media_dir",
        str(HERE / "media"),
        str(SCENES),
        scene,
    ]
    if from_animation is not None:
        cmd += ["-n", str(from_animation)]
    if subprocess.run(cmd).returncode != 0:
        return None
    height = {"l": 480, "m": 720, "h": 1080, "k": 2160}[quality]
    fps = 15 if quality == "l" else 30 if quality == "m" else 60
    return HERE / "media" / "videos" / "tokenizer" / f"{height}p{fps}" / f"{scene}.mp4"


@app.command()
def watch_scene(
    scene: str = typer.Argument(..., help="Scene class name, e.g. BPEDemo"),
    quality: str = typer.Option("l", help="l=480p fast preview, m=720p, h=1080p, k=4K"),
    from_animation: int | None = typer.Option(None, "--from-animation", "-n", help="Start from animation N"),
) -> None:
    """Re-renders SCENE every time tokenizer.py is saved and plays it in a loop.

    Args:
        scene: Name of the Scene class in tokenizer.py.
        quality: Manim quality flag letter.
        from_animation: Skip the animations before this number.

    Raises:
        typer.Exit: When the user presses Ctrl+C.
    """
    player: subprocess.Popen[bytes] | None = None
    try:
        while True:
            video = render(scene, quality, from_animation)
            if video is not None:
                if player is not None:
                    player.terminate()
                player = subprocess.Popen(["ffplay", "-loglevel", "quiet", "-loop", "0", str(video)])
            typer.echo("Waiting for changes to tokenizer.py ... (Ctrl+C to stop)")
            for _ in watch(SCENES):  # blocks until the file is saved
                break
    except KeyboardInterrupt:
        raise typer.Exit() from None
    finally:
        if player is not None:
            player.terminate()


if __name__ == "__main__":
    app()
