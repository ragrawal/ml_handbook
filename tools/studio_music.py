"""Resolve Studio music settings and mix a scene's soundtrack."""

from __future__ import annotations

import math
import subprocess
import tomllib
import wave
from array import array
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

import build_video as video
from studio_projects import (
    AUDIO,
    DEFAULTS,
    ROOT,
    VIDEOS,
    digest,
    file_digest,
    item_path,
    load_json,
    scene_document,
    write,
)

DEFAULT_MUSIC = {
    "track": "channel",
    "volume": 20.0,
    "fadeIn": 1.0,
    "fadeOut": 1.0,
    "duck": 12.0,
}
LIMITS = {"volume": 100, "fadeIn": 10, "fadeOut": 10, "duck": 30}
STUDIO_SETTINGS = VIDEOS / "studio.yaml"
SNAPSHOT_SETTINGS = ".studio-music.yaml"
CHANNEL_CONFIG = ROOT / "resources/video/channel/channel.toml"
RATE = 8000
WINDOW = RATE // 20


def studio_values(project: Path) -> dict[str, Any]:
    """Read explicit Studio overrides, including from a job's frozen inputs.

    Returns:
        The saved Studio overrides.
    """
    snapshot = project / SNAPSHOT_SETTINGS
    source = snapshot if snapshot.is_file() else STUDIO_SETTINGS
    return (yaml.safe_load(source.read_text()) or {}).get("music", {}) if source.is_file() else {}


def save_studio(path: Path, values: dict[str, Any]) -> None:
    """Persist Studio-wide music overrides."""
    write(path, yaml.safe_dump({"music": values}, sort_keys=False))


def video_values(plan: dict[str, Any]) -> dict[str, Any]:
    """Resolve explicit video overrides from current or pre-inheritance manifests.

    Returns:
        The video overrides keyed by setting.
    """
    if "music" in plan:
        return plan["music"]
    settings = plan.get("settings", {})
    overrides: dict[str, Any] = {}
    mode = settings.get("music_mode")
    if mode == "off":
        overrides["track"] = "off"
    elif mode == "custom" and settings.get("music_file"):
        overrides["track"] = "video:" + settings["music_file"]
    gain = float(settings.get("music_db", DEFAULTS["music_db"]))
    if gain != DEFAULTS["music_db"]:
        overrides["volume"] = min(100, 100 * 10 ** (min(0, gain) / 20))
    return overrides


def rows(parent: dict[str, Any], values: dict[str, Any], origin: str, local: str) -> dict[str, Any]:
    """Describe effective values and where each one comes from.

    Returns:
        Settings with inheritance and reset information.
    """
    return {
        key: {
            "value": values.get(key, row["value"]),
            "parent": row["value"],
            "source": local if key in values else row.get("source", origin),
            "changed": key in values,
        }
        for key, row in parent.items()
    }


def track_directory(project: Path, scope: str) -> Path:
    """Locate the track library for a scope.

    Returns:
        The directory used for shared or video tracks.
    """
    if scope == "studio":
        return project / ".studio-tracks" if (project / SNAPSHOT_SETTINGS).is_file() else VIDEOS / "music"
    return project / "music"


def track_path(project: Path, track: str) -> Path | None:
    """Locate an uploaded audio track.

    Returns:
        The local track path when the selection refers to an existing upload.
    """
    scope, _, name = track.partition(":")
    if scope not in {"studio", "video"} or not name or Path(name).name != name or Path(name).suffix not in AUDIO:
        return None
    folder = track_directory(project, scope)
    path = folder / name
    return path if path.is_file() and path.resolve().is_relative_to(folder.resolve()) else None


def validated(project: Path, scope: str, key: str, value: object) -> str | float:
    """Validate a setting before saving it.

    Returns:
        The normalized setting value.

    Raises:
        ValueError: If a value is outside its supported range or refers to an unavailable track.
    """
    if key == "track":
        if isinstance(value, str) and (
            value in ("off", "channel")
            or (track_path(project, value) and (scope != "studio" or value.startswith("studio:")))
        ):
            return value
        raise ValueError("Choose an available background track.")
    try:
        number = float(str(value))
    except (TypeError, ValueError) as error:
        raise ValueError("Enter a number for this music setting.") from error
    if not 0 <= number <= LIMITS[key]:
        raise ValueError(f"Enter a value between 0 and {LIMITS[key]}.")
    return number


def effective(project: Path, plan: dict[str, Any]) -> list[dict[str, Any]]:
    """Resolve the independent music settings in scene order.

    Returns:
        A list of effective mixes.
    """
    base = {**DEFAULT_MUSIC, **studio_values(project), **video_values(plan)}
    return [{**base, **scene_document(item_path(project, ident)).get("music", {})} for ident in plan["scenes"]]


def fingerprint(project: Path, mixes: list[dict[str, Any]]) -> str:
    """Fingerprint the mix and source tracks used by an artifact.

    Returns:
        The complete music input version.
    """
    tracks = {audible_track(mix) for mix in mixes}
    uploaded = {track: file_digest(track_path(project, track)) for track in tracks - {"off", "channel"}}
    return digest([mixes, uploaded, channel_version() if "channel" in tracks else ""])


def channel_version() -> str:
    """Fingerprint the channel intro and soundtrack assets.

    Returns:
        The channel audio version.
    """
    if not CHANNEL_CONFIG.is_file():
        return ""
    config = tomllib.loads(CHANNEL_CONFIG.read_text())
    return digest([file_digest(CHANNEL_CONFIG), file_digest(ROOT / "resources/video" / config["track"])])


def audible_track(mix: dict[str, Any]) -> str:
    """Find the track that plays in a scene.

    Returns:
        The track identity, or off at zero volume.
    """
    return mix["track"] if mix["volume"] > 0 else "off"


def preview_source(project: Path, ident: str) -> Path:
    """Find the dry clip to use for listening to a scene.

    Returns:
        The synced clip when a take is selected, otherwise the visual preview.
    """
    home = item_path(project, ident)
    voice = load_json(home / "voice/voice.json")
    return home / "renders" / ("with-voice.mp4" if voice.get("selected") else "preview-480p.mp4")


def planned_length(project: Path, ident: str) -> float:
    """Estimate the length of a scene without a preview.

    Returns:
        The same duration used by its draft placeholder.
    """
    beats = scene_document(item_path(project, ident))["beats"]
    return max(3, round(sum(len(row.get("say", "").split()) for row in beats) / 2.4, 1))


def mix_version(project: Path, plan: dict[str, Any], ident: str, transition: bool) -> str:
    """Fingerprint the clips and music involved in a preview.

    Returns:
        The version for the standalone scene or its transition.
    """
    index = plan["scenes"].index(ident)
    start = max(0, index - int(transition))
    mixes = effective(project, plan)
    tracks = [audible_track(mix) for mix in mixes]
    run = start
    while run and tracks[run - 1] == tracks[run] and tracks[run] != "off":
        run -= 1
    marks = []
    for position in range(run, index + 1):
        scene_id = plan["scenes"][position]
        clip = preview_source(project, scene_id)
        present = clip.is_file()
        meta = load_json(clip.with_suffix(".json")) if present else {}
        length = (meta.get("duration") or video.duration(clip)) if present else planned_length(project, scene_id)
        stamp = (meta.get("artifact") or file_digest(clip)) if position >= start else None
        marks.append([clip.name, stamp, length, present])
    return digest([marks, fingerprint(project, mixes[start : index + 1]), tracks[max(0, start - 1) : index + 2]])


def envelope(
    clip: Path, length: float, mix: dict[str, Any], fade_in: bool, fade_out: bool, output: Path
) -> dict[str, Any]:
    """Write a gain envelope and sample its waveform for the mix preview.

    Returns:
        The narration peaks and music levels over time.
    """
    raw = subprocess.check_output(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", str(clip), "-map", "0:a", "-ac", "1", "-ar", str(RATE),
         "-f", "s16le", "-"],
    )  # fmt: skip
    samples = array("h")
    samples.frombytes(raw)
    count = max(1, round(length * RATE))
    volume = mix["volume"] / 100 if audible_track(mix) != "off" else 0
    rise = min(mix["fadeIn"], length / 2) if fade_in else 0
    fall = min(mix["fadeOut"], length / 2) if fade_out else 0
    floor = 10 ** (-mix["duck"] / 20)
    gain = 1.0
    data = array("h")
    peaks, levels = [], []
    previous = 0.0 if rise else volume
    for start in range(0, count, WINDOW):
        chunk = samples[start : start + WINDOW]
        peak = max(map(abs, chunk), default=0) / 32768
        rms = math.sqrt(sum(value * value for value in chunk) / max(1, len(chunk))) / 32768
        target = 1 - (1 - floor) * min(1, max(0, (rms - 0.008) / 0.035))
        gain += (target - gain) * (0.85 if target < gain else 0.14)
        peaks.append(round(peak, 3))
        end = min(start + WINDOW, count)
        ramp_in = min(1, end / RATE / rise) if rise else 1.0
        ramp_out = min(1, max(0, length - end / RATE) / fall) if fall else 1.0
        level = volume * gain * ramp_in * ramp_out
        levels.append(round(level, 3))
        data.extend(
            round(32767 * (previous + (level - previous) * (i + 1) / (end - start))) for i in range(end - start)
        )
        previous = level
    with wave.open(str(output), "wb") as audio:
        audio.setparams((1, 2, RATE, 0, "NONE", ""))
        audio.writeframes(data.tobytes())
    return {"peaks": peaks, "levels": levels, "duration": length}


class Mixer:
    """Apply one music schedule to dry clips and their listening previews."""

    def __init__(
        self, project: Path, work: Path, channel: video.Channel, bed: Path, mixes: list[dict[str, Any]]
    ) -> None:
        """Set up the track library and scene order."""
        self.project, self.work, self.channel = project, work, channel
        self.mixes = mixes
        self.tracks = [audible_track(mix) for mix in mixes]
        self.prepared = {"channel": bed}

    def track(self, name: str) -> Path:
        """Prepare the normalized looping bed.

        Returns:
            The audio file to use.

        Raises:
            ValueError: If the selected track is missing.
        """
        if name not in self.prepared:
            source = track_path(self.project, name)
            if source is None:
                raise ValueError(f"The background track {name} is missing. Choose another track in Music & mix.")
            destination = self.work / f"music-{len(self.prepared)}.wav"
            video.set_loudness(source, destination, self.channel.bed_lufs)
            self.prepared[name] = destination
        return self.prepared[name]

    def render(
        self, index: int, clips: list[Path], lengths: list[float], *, plot: bool = False
    ) -> tuple[Path, dict[str, Any]]:
        """Mix one clip using its position within a continuous music run.

        Returns:
            The clip with music and optional plotted levels.
        """
        clip, name = clips[index], self.tracks[index]
        if name == "off" and not plot:
            return clip, {}
        start = index
        while start and self.tracks[start - 1] == name:
            start -= 1
        end_run = index + 1 == len(clips) or self.tracks[index + 1] != name
        gain = self.work / f"gain-{index}.wav"
        length = lengths[index]
        chart = envelope(clip, length, self.mixes[index], index == start, end_run, gain)
        if name == "off":
            return clip, chart
        track = self.track(name)
        offset = sum(lengths[start:index]) % video.duration(track)
        mixed = self.work / f"mixed-{index}.mp4"
        video.run(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(clip), "-stream_loop", "-1",
                "-ss", str(offset), "-i", str(track), "-i", str(gain),
                "-filter_complex",
                "[1:a]aresample=48000,aformat=channel_layouts=stereo[bed];"
                "[2:a]aresample=48000,pan=stereo|c0=c0|c1=c0[gain];"
                "[bed][gain]amultiply[music];"
                "[0:a][music]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=disabled:latency=1[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-t", f"{length:.6f}", str(mixed),
            ]
        )  # fmt: skip
        return mixed, chart if plot else {}
