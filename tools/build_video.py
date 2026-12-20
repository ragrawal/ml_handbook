"""Build a finished video: splash + Manim scenes + voice-over + background music.

Inputs are read from three roots (see resources/video/README.md):

    scenes/<path>/               code only: sNN_<name>.py scenes and common.py
    resources/video/<path>/      everything else: script.md (words + cues), video.toml, voice/<scene>.wav
    resources/video/channel/     shared: channel.toml, music/
    build/video/<path>/          output (git-ignored): media/, work/, preview/, final.mp4

Run from the repo root:

    uv run --group animations python tools/build_video.py bert/01-why-text-needs-vectors

Every scene is its own file and is rendered on its own, so scenes share nothing. Steps: render the
splash, fit each scene's pace to its voice-over, render the scenes, put each voice on its clip,
join, then lay the music under the voice (it ducks while you speak).
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Annotated, NamedTuple, cast

import typer
from script import REMOVED_SCENE, SCENE

ROOT = Path(__file__).resolve().parents[1]
QUALITY: dict[str, tuple[str, int]] = {"l": ("480p15", 15), "m": ("720p30", 30), "h": ("1080p60", 60)}
MUSIC_FILE = re.compile(r"track-[0-9a-f]{32}-([a-z0-9-]+)\.(?:m4a|mp3|wav|flac|ogg|aiff)")
SPLASH = ROOT / "scenes/channel/splash/unboxing_ml_intro.py"
SPLASH_CLASS = "UnboxingMLIntro"
MAX_PACE = 12.0
MIN_BLOCK_PACE = 0.3  # a block may run its holds shorter than written, down to this
MAX_PARALLEL = 3  # scenes rendered at the same time
LOUDNESS_TARGET = -16.0  # LUFS of the finished video

app = typer.Typer(add_completion=False, help=__doc__)


@dataclass(frozen=True)
class Config:
    """Settings of one video, read from its `video.toml`.

    Attributes:
        rel: Path of the video below `scenes/`, for example `bert/01-why-text-needs-vectors`.
        music_db: Level of the music under the voice, in dB.
        lead: Seconds of quiet before the voice starts in a scene.
        tail: Seconds of quiet after the voice ends in a scene.
        pace: Manual pace per scene from `[pace]`. These skip the automatic fit.
        sync: Per scene from `[sync]`: the second in the voice file where each block of the script
            starts. The first entry is 0. These scenes get one pace per block.
        voice_db: Gain applied to the voice, in dB.
        fit_voice: Fit animation holds to narration when enabled.
        hold_scale: Multiplier for holds that have no fitted or manual pace.
        music_mode: Mix the channel bed, a project track, or no bed.
        music_file: File name of a track in the project's music directory.
    """

    rel: str
    music_db: float
    lead: float
    tail: float
    pace: dict[str, float]
    sync: dict[str, list[float]]
    voice_db: float = 0.0
    fit_voice: bool = True
    hold_scale: float = 1.0
    music_mode: str = "channel"
    music_file: str = ""

    @property
    def source(self) -> Path:
        """Folder with the scene files."""
        return ROOT / "scenes" / self.rel

    @property
    def resources(self) -> Path:
        """Folder with this video's script, settings and voice files."""
        return ROOT / "resources/video" / self.rel

    @property
    def build(self) -> Path:
        """Folder for everything generated."""
        return ROOT / "build/video" / self.rel


@dataclass(frozen=True)
class Scene:
    """One scene file.

    Attributes:
        name: Scene name from the file name, for example `02_one_hot`.
        number: The scene number, for example 2.
        script: The file `sNN_<name>.py`.
        cls: The Manim class in it, for example `OneHot`.
    """

    name: str
    number: int
    script: Path
    cls: str


def find_scenes(cfg: Config, *, script_text: str | None = None) -> list[Scene]:
    """List the video’s available scene files in play order.

    A file `s02_one_hot.py` is scene `02_one_hot` and holds the class `OneHot`.

    Args:
        cfg: The video settings.
        script_text: Script snapshot when the caller already has it.

    Returns:
        The scenes, ordered by number.

    Raises:
        typer.BadParameter: If the folder has no active scene files.
    """
    if script_text is None:
        script_file = cfg.resources / "script.md"
        script_text = script_file.read_text() if script_file.is_file() else ""
    lines = script_text.splitlines()
    removed = {int(match[1]) for line in lines if (match := REMOVED_SCENE.match(line))}
    removed.difference_update(int(match[1]) for line in lines if (match := SCENE.match(line)))
    scenes = [
        Scene(
            name=p.stem[1:],
            number=int(p.stem[1:3]),
            script=p,
            cls="".join(w.title() for w in p.stem[4:].split("_")),
        )
        for p in sorted(cfg.source.glob("s[0-9][0-9]_*.py"))
        if int(p.stem[1:3]) not in removed
    ]
    if not scenes:
        raise typer.BadParameter(f"no active sNN_<name>.py scenes in {cfg.source.relative_to(ROOT)}")
    return scenes


def load_config(rel: str, *, require_toml: bool = True) -> Config:
    """Reads `resources/video/<rel>/video.toml`.

    Args:
        rel: Path of the video below `scenes/`.
        require_toml: Require video.toml when loading settings for a render.

    Returns:
        The settings, with defaults for what the file leaves out.

    Raises:
        typer.BadParameter: If the folder or its `video.toml` does not exist.
    """
    toml_path = ROOT / "resources/video" / rel / "video.toml"
    if require_toml and not toml_path.is_file():
        raise typer.BadParameter(f"missing {toml_path.relative_to(ROOT)}")
    data = tomllib.loads(toml_path.read_text()) if toml_path.is_file() else {}
    production_path = toml_path.with_name("production.json")
    production = json.loads(production_path.read_text()) if production_path.is_file() else {}
    values = {**data, **production}
    return Config(
        rel=rel,
        music_db=float(values.get("music_db", -14.0)),
        lead=float(values.get("lead", 0.5)),
        tail=float(values.get("tail", 1.0)),
        pace={k: float(v) for k, v in data.get("pace", {}).items()},
        sync={k: [float(t) for t in v] for k, v in data.get("sync", {}).items()},
        voice_db=float(values.get("voice_db", 0.0)),
        fit_voice=bool(values.get("fit_voice", True)),
        hold_scale=float(values.get("hold_scale", 1.0)),
        music_mode=str(values.get("music_mode", "channel")),
        music_file=str(values.get("music_file", "")),
    )


@dataclass(frozen=True)
class Channel:
    """Channel-wide audio settings, read from `resources/video/channel/channel.toml`.

    Attributes:
        track: The music track.
        splash_start: Where in the track the splash sound starts, in seconds.
        bed_end: Where the music in the track ends, in seconds.
        loop_fade: Seconds cross-faded where the bed loops.
        bed_fade_in: Seconds the bed takes to fade in. It starts this long before the splash ends, while
            the splash sound fades out, so the music slides from one to the other.
        splash_lufs: Loudness of the splash sound.
        bed_lufs: Loudness of the bed, before the per-video `music_db`.
        intro_lift_db: Extra level of the bed when it starts, in dB. It falls to 0 over `intro_s`, so the
            music does not vanish after the splash and settles under the voice.
        intro_s: Seconds the extra level holds before it falls to 0 over 3 s.
    """

    track: Path
    splash_start: float
    bed_end: float
    loop_fade: float
    bed_fade_in: float
    splash_lufs: float
    bed_lufs: float
    intro_lift_db: float = 0.0
    intro_s: float = 7.0


def load_channel() -> Channel:
    """Reads `resources/video/channel/channel.toml`.

    Returns:
        The channel audio settings.

    Raises:
        typer.BadParameter: If the file or the track is missing.
    """
    toml_path = ROOT / "resources/video/channel/channel.toml"
    if not toml_path.is_file():
        raise typer.BadParameter(f"missing {toml_path.relative_to(ROOT)}")
    data = tomllib.loads(toml_path.read_text())
    track = ROOT / "resources/video" / data["track"]
    if not track.is_file():
        raise typer.BadParameter(f"missing music track {track.relative_to(ROOT)}")
    return Channel(
        track=track,
        splash_start=float(data["splash_start"]),
        bed_end=float(data["bed_end"]),
        loop_fade=float(data.get("loop_fade", 4.0)),
        bed_fade_in=float(data.get("bed_fade_in", 1.5)),
        splash_lufs=float(data.get("splash_lufs", -18.0)),
        bed_lufs=float(data.get("bed_lufs", -20.0)),
        intro_lift_db=float(data.get("intro_lift_db", 0.0)),
        intro_s=float(data.get("intro_s", 7.0)),
    )


def run(cmd: list[str], env: dict[str, str] | None = None) -> None:
    """Runs a command and stops with its error output if it fails.

    Args:
        cmd: The command and its arguments.
        env: Extra environment variables.

    Raises:
        typer.Exit: If the command fails.
    """
    result = subprocess.run(cmd, cwd=ROOT, env={**os.environ, **(env or {})}, capture_output=True, text=True)
    if result.returncode != 0:
        typer.echo(f"FAILED: {' '.join(cmd)}\n{result.stderr[-2000:]}", err=True)
        raise typer.Exit(1)


def duration(path: Path) -> float:
    """Returns the length of a media file in seconds.

    Args:
        path: The audio or video file.

    Returns:
        The length in seconds.
    """
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(out.stdout.strip())


def loudness(path: Path) -> float:
    """Measures the integrated loudness of an audio file.

    Args:
        path: The audio file.

    Returns:
        The loudness in LUFS.
    """
    out = subprocess.run(
        ["ffmpeg", "-nostats", "-hide_banner", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    summary = out.stderr.split("Summary:")[-1]
    return float(summary.split("I:")[1].split("LUFS")[0])


def render_manim(
    script: Path, cls: str, quality: str, media: Path, pace: float | list[float] = 1.0, marks: Path | None = None
) -> Path:
    """Renders one Manim scene and returns the clip.

    Args:
        script: The Python file with the scene class.
        cls: The class to render.
        quality: One of `l`, `m`, `h`.
        media: The Manim media folder for this scene.
        pace: Hold stretch, passed as VIDEO_PACES: one number for the scene, or one per block.
        marks: If given, the scene writes the time each block starts into this JSON file.

    Returns:
        The rendered clip `<media>/videos/<script>/<quality>/<cls>.mp4`.
    """
    res_dir, _ = QUALITY[quality]
    cmd = [sys.executable, "-m", "manim", "render", f"-q{quality}", "--media_dir", str(media), str(script), cls]
    paces = pace if isinstance(pace, list) else [pace]
    env = {
        "VIDEO_PACES": ",".join(f"{p:.4f}" for p in paces),
        "PYTHONPATH": str(script.parent),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if marks:
        marks.parent.mkdir(parents=True, exist_ok=True)
        marks.unlink(missing_ok=True)
        env["VIDEO_MARKS"] = str(marks)
    run(cmd, env=env)
    return media / "videos" / script.stem / res_dir / f"{cls}.mp4"


def find_voice(cfg: Config, name: str) -> Path | None:
    """Finds the voice file of a scene.

    Args:
        cfg: The video settings.
        name: The scene name, for example `01_pain`.

    Returns:
        The file `resources/video/<rel>/voice/<name>.*`, or None if there is none. If there are
        several (for example a new `.m4a` next to an old `.wav`), the newest one.
    """
    found = sorted((cfg.resources / "voice").glob(f"{name}.*"), key=lambda f: f.stat().st_mtime)
    if len(found) > 1:
        typer.echo(f"warning: {len(found)} voice files for {name}; using the newest, {found[-1].name}", err=True)
    return found[-1] if found else None


class Calib(NamedTuple):
    """One calibration render.

    Attributes:
        length: Length of the clip in seconds.
        blocks: Second at which each block starts (empty if the scene never calls `block`).
        end: Second at which the scene ends.
    """

    length: float
    blocks: list[float]
    end: float


def fit_blocks(cfg: Config, name: str, voice_s: float, one: Calib, two: Calib) -> list[float]:
    """Finds one pace per block so each block starts when its words start in the voice.

    A block lasts `plays + holds * pace`. Two renders (pace 1 and 2) give both parts of each
    block. Blocks are fitted in order, so a block that cannot be stretched (no holds) or cannot
    be shortened enough does not push the later blocks off: they are fitted from where it really ended.

    Args:
        cfg: The video settings, with the `[sync]` table.
        name: The scene name.
        voice_s: Length of the voice file.
        one: The render at pace 1.
        two: The render at pace 2.

    Returns:
        The pace of each block.

    Raises:
        typer.BadParameter: If `[sync]` and the scene's `self.block()` calls do not match.
    """
    starts = cfg.sync[name]
    n = len(starts)
    if len(one.blocks) != n:
        raise typer.BadParameter(
            f"{name}: [sync] lists {n} block starts but the scene calls self.block() {len(one.blocks)} times"
        )
    e1, e2 = [*one.blocks, one.end], [*two.blocks, two.end]
    want = [0.0, *(cfg.lead + t for t in starts[1:]), cfg.lead + voice_s + cfg.tail]
    paces: list[float] = []
    actual = 0.0
    for i in range(n):
        d1, d2 = e1[i + 1] - e1[i], e2[i + 1] - e2[i]
        hold, fixed = d2 - d1, 2 * d1 - d2
        target = want[i + 1] - actual
        pace = 1.0 if hold < 0.3 else min(MAX_PACE, max(MIN_BLOCK_PACE, (target - fixed) / hold))
        length = fixed + hold * pace
        if abs(length - target) > 0.3:
            why = "has no hold() to stretch" if hold < 0.3 else "hit the pace limit"
            typer.echo(f"  warn: {name} block {i + 1} {why}: lasts {length:.1f}s, the voice wants {target:.1f}s")
        actual += length
        paces.append(pace)
    return paces


def fit_paces(cfg: Config, scenes: list[Scene], voices: dict[str, float]) -> dict[str, list[float]]:
    """Finds, for each scene, the pace at which the animation lasts as long as its voice.

    A `[pace]` entry in video.toml wins. Otherwise: pace stretches only the holds, and a scene's
    length is `plays + holds * pace`, so two quick renders (pace 1 and 2) give both parts. A scene
    with a `[sync]` entry gets one pace per block (see `fit_blocks`). Each answer is cached until
    that scene file, common.py, that voice, or the lead, tail or sync times change.

    Args:
        cfg: The video settings.
        scenes: The scenes to fit.
        voices: Voice length per scene name.

    Returns:
        The pace per scene name: one number, or one per block. Scenes without a voice are left out (pace 1).
    """
    shared = (cfg.source / "common.py").read_bytes()
    keys = {
        sc.name: hashlib.sha1(
            sc.script.read_bytes()
            + shared
            + f"{voices[sc.name]:.3f}{cfg.lead}{cfg.tail}{cfg.sync.get(sc.name)}".encode()
        ).hexdigest()
        for sc in scenes
        if sc.name in voices and sc.name not in cfg.pace
    }
    cache_file = cfg.build / "paces.json"
    cache: dict[str, dict[str, object]] = json.loads(cache_file.read_text()) if cache_file.is_file() else {}
    stale = [sc for sc in scenes if sc.name in keys and cache.get(sc.name, {}).get("key") != keys[sc.name]]

    def measure(sc: Scene) -> tuple[Calib, Calib]:
        calibs: list[Calib] = []
        for p in (1, 2):
            media = cfg.build / f"calibrate/{sc.name}/p{p}"
            marks = media / "marks.json"
            clip = render_manim(sc.script, sc.cls, "l", media, float(p), marks)
            seen: dict[str, list[float] | float] = (
                json.loads(marks.read_text()) if marks.is_file() else {"blocks": [], "end": 0.0}
            )
            calibs.append(
                Calib(duration(clip), list(cast("list[float]", seen["blocks"])), float(cast("float", seen["end"])))
            )
        return calibs[0], calibs[1]

    if stale:
        typer.echo(f"fitting pace of {', '.join(sc.name for sc in stale)} to the voice (2 quick renders each)...")
        with ThreadPoolExecutor(max_workers=MAX_PARALLEL) as pool:
            results = list(pool.map(measure, stale))
        for sc, (one, two) in zip(stale, results, strict=True):
            if sc.name in cfg.sync:
                cache[sc.name] = {"key": keys[sc.name], "paces": fit_blocks(cfg, sc.name, voices[sc.name], one, two)}
                continue
            hold = two.length - one.length
            if hold < 0.5:
                typer.echo(f"  warn: {sc.name} has no holds to stretch; its last frame will freeze for the voice")
                cache[sc.name] = {"key": keys[sc.name], "paces": [1.0]}
                continue
            target = cfg.lead + voices[sc.name] + cfg.tail
            pace = min(MAX_PACE, max(1.0, (target - (one.length - hold)) / hold))
            cache[sc.name] = {"key": keys[sc.name], "paces": [pace]}
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(cache, indent=2))
    fitted = {n: cast("list[float]", cache[n]["paces"]) for n in keys}
    return {**fitted, **{n: [v] for n, v in cfg.pace.items()}}


def make_segment(cfg: Config, clip: Path, voice: Path | None, out: Path, fps: int) -> float:
    """Puts one voice file on one clip. The last frame holds if the voice is longer.

    The segment is rebuilt only if the clip, the voice or the settings changed.

    Args:
        cfg: The video settings.
        clip: The scene clip.
        voice: The voice file, or None for a silent segment.
        out: The segment file to write.
        fps: Frame rate of the output.

    Returns:
        The length of the segment in seconds.
    """
    digest = hashlib.sha1(clip.read_bytes() + (voice.read_bytes() if voice else b""))
    digest.update(f"{cfg.lead}{cfg.tail}{fps}{cfg.voice_db}".encode())
    key_file = out.with_suffix(".key")
    if out.is_file() and key_file.is_file() and key_file.read_text() == digest.hexdigest():
        return duration(out)
    clip_s = duration(clip)
    voice_s = duration(voice) if voice else 0.0
    total = max(clip_s, cfg.lead + voice_s + cfg.tail) if voice else clip_s
    audio_in = ["-i", str(voice)] if voice else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    delay = int(cfg.lead * 1000)
    a_filter = (
        f"[1:a]adelay={delay}:all=1,volume={cfg.voice_db}dB,aresample=48000,aformat=channel_layouts=stereo,apad[a]"
    )
    v_filter = f"[0:v]fps={fps},tpad=stop_mode=clone:stop_duration={total - clip_s:.3f},format=yuv420p[v]"
    run(
        [
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(clip), *audio_in,
            "-filter_complex", f"{v_filter};{a_filter}", "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}",
            "-c:v", "libx264", "-crf", "18", "-c:a", "aac", "-b:a", "192k", str(out),
        ]
    )  # fmt: skip
    key_file.write_text(digest.hexdigest())
    return total


def set_loudness(src: Path, out: Path, lufs: float) -> None:
    """Writes a copy of an audio file with one fixed gain so that it measures `lufs`.

    Args:
        src: The audio file to measure.
        out: The file to write.
        lufs: The loudness to reach.
    """
    gain = lufs - loudness(src)
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", f"volume={gain:.2f}dB", str(out)])


def channel_audio(ch: Channel, splash_s: float) -> tuple[Path, Path]:
    """Cuts the splash sound and the looping music bed out of the channel track.

    The splash sound is `splash_s` seconds of the track from `splash_start`. The bed is the rest of
    the track from there to `bed_end`, with its end cross-faded into its start so that it loops
    without a jump. Both are cached until the track, the settings or the splash length change.

    Args:
        ch: The channel audio settings.
        splash_s: Length of the splash in seconds.

    Returns:
        The splash sound and the bed, both as wav files under `build/video/channel/music/`.
    """
    out = ROOT / "build/video/channel/music"
    out.mkdir(parents=True, exist_ok=True)
    sting, bed, key_file = out / "splash.wav", out / "bed.wav", out / "key"
    key = hashlib.sha1(ch.track.read_bytes() + f"{ch}{splash_s:.3f}".encode()).hexdigest()
    if sting.is_file() and bed.is_file() and key_file.is_file() and key_file.read_text() == key:
        return sting, bed
    cut = ["ffmpeg", "-y", "-loglevel", "error"]
    fade_out = ch.bed_fade_in
    run(
        [*cut, "-ss", f"{ch.splash_start}", "-t", f"{splash_s:.3f}", "-i", str(ch.track), "-af",
         f"afade=t=in:d=0.3,afade=t=out:st={splash_s - fade_out:.3f}:d={fade_out}:curve=qsin", str(out / "sting_raw.wav")]
    )  # fmt: skip
    set_loudness(out / "sting_raw.wav", sting, ch.splash_lufs)
    start = ch.splash_start + splash_s - fade_out  # the bed starts under the end of the splash
    length, f = ch.bed_end - start, ch.loop_fade
    seam = (
        f"[0:a]atrim={f}:{length - f},asetpts=PTS-STARTPTS[mid];"
        f"[0:a]atrim={length - f}:{length},asetpts=PTS-STARTPTS[tail];"
        f"[0:a]atrim=0:{f},asetpts=PTS-STARTPTS[head];"
        f"[tail][head]acrossfade=d={f}[x];[mid][x]concat=n=2:v=0:a=1[a]"
    )
    run(
        [*cut, "-ss", f"{start:.3f}", "-t", f"{length:.3f}", "-i", str(ch.track),
         "-filter_complex", seam, "-map", "[a]", str(out / "bed_raw.wav")]
    )  # fmt: skip
    set_loudness(out / "bed_raw.wav", bed, ch.bed_lufs)
    key_file.write_text(key)
    return sting, bed


def join_and_mix(
    cfg: Config, ch: Channel, segments: list[Path], work: Path, final: Path, bed: Path | None, bed_start: float
) -> None:
    """Joins the segments and lays the music under the voice.

    Args:
        cfg: The video settings.
        ch: The channel audio settings.
        segments: The segment files in play order.
        work: Folder for the list file and the joined video.
        final: The finished video to write.
        bed: The looping music bed, or None for narration and splash audio only.
        bed_start: When the bed starts, in seconds (the splash end minus the cross-fade).
    """
    listing = work / "segments.txt"
    listing.write_text("".join(f"file '{s.resolve()}'\n" for s in segments))
    joined = work / "joined.mp4"
    run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(listing),
            "-c",
            "copy",
            str(joined),
        ]
    )
    source = joined
    if bed:
        total = duration(joined)
        fade = min(3.0, total)
        mix = (
            f"[0:a]asplit=2[voice][side0];"
            # the splash sound must not duck the music: only the voice listens (the splash ends at bed_start + the cross-fade)
            f"[side0]volume=0:enable='lt(t,{bed_start + ch.bed_fade_in:.3f})'[side];"
            f"[1:a]aresample=48000,aformat=channel_layouts=stereo,volume='pow(10,({cfg.music_db}+{ch.intro_lift_db}*max(0,min(1,1-(t-{ch.intro_s})/3)))/20)':eval=frame,"
            f"afade=t=in:d={ch.bed_fade_in}:curve=qsin,adelay={int(bed_start * 1000)}:all=1,"
            f"afade=t=out:st={total - fade:.3f}:d={fade}[music];"
            "[music][side]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=600[ducked];"
            "[voice][ducked]amix=inputs=2:duration=first:normalize=0[a]"
        )
        source = work / "mixed.wav"
        run(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(joined), "-stream_loop", "-1", "-i", str(bed),
                "-filter_complex", mix, "-map", "[a]", "-t", f"{total:.3f}", str(source),
            ]
        )  # fmt: skip
    # One fixed gain for the whole file. (loudnorm in one pass would boost the quiet splash.)
    gain = LOUDNESS_TARGET - loudness(source)
    run(
        [
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(joined), "-i", str(source),
            "-map", "0:v", "-map", "1:a", "-af", f"volume={gain:.2f}dB,alimiter=limit=0.84:level=disabled",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(final),
        ]
    )  # fmt: skip


def project_bed(cfg: Config, channel: Channel, channel_bed: Path, work: Path) -> Path | None:
    """Select and normalize the project's background audio.

    Args:
        cfg: Per-video music settings.
        channel: Shared loudness and loop settings.
        channel_bed: The channel's prepared music bed.
        work: Directory for cached project audio.

    Returns:
        Music ready for looping, or None when the bed is disabled.

    Raises:
        typer.BadParameter: If the custom track is missing or too short.
    """
    if cfg.music_mode == "off":
        return None
    if cfg.music_mode != "custom":
        return channel_bed
    track = cfg.resources / "music" / cfg.music_file
    if not MUSIC_FILE.fullmatch(cfg.music_file) or not track.is_file():
        raise typer.BadParameter("Select an uploaded background track in Video settings.")
    bed = work / "project_bed.wav"
    key_file = bed.with_suffix(".key")
    key = f"{cfg.music_file}:{track.stat().st_mtime_ns}:{channel.loop_fade}:{channel.bed_lufs}"
    if bed.is_file() and key_file.is_file() and key_file.read_text() == key:
        return bed
    length = duration(track)
    if length < 1.0:
        raise typer.BadParameter("A background track needs at least one second of audio.")
    fade = min(channel.loop_fade, length / 4)
    seam = (
        f"[0:a]atrim={fade}:{length - fade},asetpts=PTS-STARTPTS[mid];"
        f"[0:a]atrim={length - fade}:{length},asetpts=PTS-STARTPTS[tail];"
        f"[0:a]atrim=0:{fade},asetpts=PTS-STARTPTS[head];"
        f"[tail][head]acrossfade=d={fade}[x];[mid][x]concat=n=2:v=0:a=1[a]"
    )
    raw = work / "project_bed_raw.wav"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(track), "-filter_complex", seam, "-map", "[a]", str(raw)])
    set_loudness(raw, bed, channel.bed_lufs)
    key_file.write_text(key)
    return bed


def build_splash(quality: str, out: Path) -> tuple[Channel, float, Path]:
    """Renders the splash and puts the channel sound on it.

    Args:
        quality: One of `l`, `m`, `h`.
        out: The splash clip with sound to write.

    Returns:
        The channel settings, the splash length in seconds, and the music bed.
    """
    channel = load_channel()
    splash = render_manim(SPLASH, SPLASH_CLASS, quality, ROOT / "build/video/channel/splash/media")
    splash_s = duration(splash)
    sting, bed = channel_audio(channel, splash_s)
    out.parent.mkdir(parents=True, exist_ok=True)
    no_gaps = Config(rel="channel", music_db=0.0, lead=0.0, tail=0.0, pace={}, sync={})  # the sound starts at 0 s
    make_segment(no_gaps, splash, sting, out, QUALITY[quality][1])
    return channel, splash_s, bed


def report(
    cfg: Config, scene: Scene, clip_s: float, voice: Path | None, pace: list[float], total: float, fit: bool
) -> None:
    """Prints one row of the result table.

    Args:
        cfg: The video settings.
        scene: The scene.
        clip_s: Length of the animation.
        voice: The voice file, if any.
        pace: The pace used for the scene: one number, or one per block.
        total: The length of the segment.
        fit: Whether voice fitting was enabled for the build.
    """
    how = "written"
    if scene.name in cfg.pace:
        how = "manual"
    elif voice and fit:
        how = "sync" if scene.name in cfg.sync else "fit"
    shown = f"{pace[0]:>7.2f}" if len(pace) == 1 else f"{'blocks':>7}"
    typer.echo(
        f"{scene.name:<14}{clip_s:>9.1f}s{(duration(voice) if voice else 0):>7.1f}s"
        f"{shown} {how:<7}{total - clip_s:>5.1f}s"
    )


def report_blocks(cfg: Config, scene: Scene, marks: Path, pace: list[float]) -> None:
    """Prints, for a scene with `[sync]`, when each block really starts against when its words start.

    Args:
        cfg: The video settings.
        scene: The scene.
        marks: The block times the final render wrote.
        pace: The pace of each block.
    """
    if scene.name not in cfg.sync or not marks.is_file():
        return
    seen = json.loads(marks.read_text())["blocks"]
    typer.echo(f"  {scene.name}: block starts, in seconds from the start of the clip")
    typer.echo(f"  {'block':<7}{'voice says':>11}{'animation':>11}{'late(+)':>9}{'pace':>7}")
    for i, (t, a, p) in enumerate(zip(cfg.sync[scene.name], seen, pace, strict=True), start=1):
        want = 0.0 if i == 1 else cfg.lead + t
        typer.echo(f"  {i:<7}{want:>10.1f}s{a:>10.1f}s{a - want:>+9.1f}{p:>7.2f}")


def pick(scenes: list[Scene], wanted: str) -> Scene:
    """Finds the scene a user asked for.

    Args:
        scenes: All scenes of the video.
        wanted: A number or a name, for example `2`, `02` or `02_one_hot`.

    Returns:
        The scene.

    Raises:
        typer.BadParameter: If there is no such scene.
    """
    found = re.match(r"\d+", wanted)
    number = int(found.group()) if found else -1
    for sc in scenes:
        if sc.number == number:
            return sc
    raise typer.BadParameter(f"no scene {wanted!r}; have {', '.join(sc.name for sc in scenes)}")


@app.command()
def main(
    video: Annotated[str | None, typer.Argument(help="Path below scenes/, e.g. bert/01-why-text-needs-vectors")] = None,
    quality: Annotated[str, typer.Option("--quality", "-q", help="l = 480p15, m = 720p30, h = 1080p60")] = "l",
    scene: Annotated[
        str | None, typer.Option("--scene", "-s", help="Build only this scene (e.g. 2 or 02_one_hot) as a preview")
    ] = None,
    fit: Annotated[bool, typer.Option(help="Stretch each scene's holds to its voice-over length")] = True,
    splash: Annotated[bool, typer.Option("--splash", help="Build only the splash, with its sound")] = False,
    music: Annotated[bool, typer.Option(help="Put the background music under a --scene preview")] = True,
    visual_only: Annotated[bool, typer.Option(help="Preview a scene without recorded voice or voice timing")] = False,
    draft_output: Annotated[bool, typer.Option(help="Save the full build as draft.mp4")] = False,
) -> None:
    """Builds `build/video/<video>/final.mp4`, or with --scene one preview clip, or with --splash the splash.

    Args:
        video: Path of the video below `scenes/`.
        quality: Render quality: `l`, `m` or `h`.
        scene: Build only this scene (voice and music, no splash) into `preview/`.
        fit: Whether to stretch each scene to its voice.
        splash: Build only the splash with its sound into `build/video/channel/splash/splash.mp4`.
        music: With --scene, mix the music bed under the voice. A scene with no voice file stays silent.
        visual_only: With --scene, render at the written pace and save a silent preview separately.
        draft_output: Save the full build separately from final.mp4.

    Raises:
        typer.BadParameter: If the quality is unknown, or no video is given without --splash.
    """
    if quality not in QUALITY:
        raise typer.BadParameter("use l, m or h")
    if visual_only and (not scene or splash):
        raise typer.BadParameter("--visual-only requires --scene")
    if splash:
        out = ROOT / "build/video/channel/splash/splash.mp4"
        build_splash(quality, out)
        typer.echo(f"done: {out.relative_to(ROOT)} ({duration(out):.1f}s)")
        return
    if video is None:
        raise typer.BadParameter("give a video path, or use --splash")
    cfg = load_config(video)
    fps = QUALITY[quality][1]
    scenes = find_scenes(cfg)
    if scene:
        scenes = [pick(scenes, scene)]
    if visual_only:
        sc = scenes[0]
        work = cfg.build / "visual"
        work.mkdir(parents=True, exist_ok=True)
        media = work / "media" / sc.name
        marks = media / "marks.json"
        clip = render_manim(
            sc.script,
            sc.cls,
            quality,
            media,
            cfg.pace.get(sc.name, cfg.hold_scale),
            marks,
        )
        out = work / f"{sc.name}.mp4"
        make_segment(cfg, clip, None, out, fps)
        length = duration(out)
        poster = out.with_suffix(".jpg")
        if not poster.is_file() or poster.stat().st_mtime_ns < out.stat().st_mtime_ns:
            run(
                ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{min(4.0, length / 3):.3f}", "-i", str(out),
                 "-frames:v", "1", "-vf", "scale=854:-2", "-q:v", "3", str(poster)]
            )  # fmt: skip
        published_marks = out.with_suffix(".marks.json")
        if marks.is_file():
            marks.replace(published_marks)
        else:
            published_marks.unlink(missing_ok=True)
        typer.echo(f"done: {out.relative_to(ROOT)} ({length:.1f}s)")
        return
    voices = {sc.name: duration(v) for sc in scenes if (v := find_voice(cfg, sc.name))}
    effective_fit = fit and cfg.fit_voice
    paces = fit_paces(cfg, scenes, voices) if effective_fit and voices else {n: [v] for n, v in cfg.pace.items()}
    default_pace = [cfg.hold_scale]

    typer.echo("rendering scenes...")

    def render(sc: Scene) -> Path:
        marks = cfg.build / "media" / sc.name / "marks.json"
        return render_manim(
            sc.script, sc.cls, quality, cfg.build / "media" / sc.name, paces.get(sc.name, default_pace), marks
        )

    with ThreadPoolExecutor(max_workers=MAX_PARALLEL) as pool:
        clips = list(pool.map(render, scenes))

    work = cfg.build / ("preview" if scene else "work")
    work.mkdir(parents=True, exist_ok=True)
    scene_music = bool(scene) and music and cfg.music_mode != "off" and scenes[0].name in voices
    parts = work / "parts" if scene_music else work
    parts.mkdir(parents=True, exist_ok=True)
    typer.echo(f"{'scene':<14}{'animation':>10}{'voice':>8}{'pace':>7} {'by':<7}{'frozen':>6}")
    segments: list[Path] = []
    for sc, clip in zip(scenes, clips, strict=True):
        voice = find_voice(cfg, sc.name)
        segments.append(parts / f"{sc.name}.mp4")
        total = make_segment(cfg, clip, voice, segments[-1], fps)
        pace = paces.get(sc.name, default_pace)
        report(cfg, sc, duration(clip), voice, pace, total, effective_fit)
        if effective_fit and voice and sc.name not in cfg.pace:
            report_blocks(cfg, sc, cfg.build / "media" / sc.name / "marks.json", pace)
    if scene_music:
        channel = load_channel()
        splash_s = duration(render_manim(SPLASH, SPLASH_CLASS, quality, ROOT / "build/video/channel/splash/media"))
        _, bed = channel_audio(channel, splash_s)
        tmp = work / "tmp"
        tmp.mkdir(exist_ok=True)
        out = work / f"{scenes[0].name}.mp4"
        join_and_mix(cfg, channel, segments, tmp, out, project_bed(cfg, channel, bed, tmp), 0.0)
        typer.echo(f"done: {out.relative_to(ROOT)} (with music)")
        return
    if scene:
        typer.echo(f"done: {segments[0].relative_to(ROOT)} (no background music)")
        return

    typer.echo("rendering splash...")
    opener = work / "00_splash.mp4"
    channel, splash_s, bed = build_splash(quality, opener)
    final = cfg.build / ("draft.mp4" if draft_output else "final.mp4")
    join_and_mix(
        cfg,
        channel,
        [opener, *segments],
        work,
        final,
        project_bed(cfg, channel, bed, work),
        splash_s - channel.bed_fade_in,
    )
    typer.echo(f"done: {final.relative_to(ROOT)} ({duration(final):.1f}s)")


if __name__ == "__main__":
    app()
