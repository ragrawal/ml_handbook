"""Serve the scene-based Unboxing ML Studio on the loopback interface."""

from __future__ import annotations

import json
import math
import mimetypes
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from difflib import SequenceMatcher
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import RLock, Thread
from typing import Any
from urllib.parse import parse_qs, quote, unquote, urlsplit
from uuid import uuid4

import typer
import yaml  # type: ignore[import-untyped]

import studio_music as music
import studio_usage as usage
from studio_projects import (
    AUDIO,
    DEFAULTS,
    ROOT,
    VIDEOS,
    beat,
    create,
    digest,
    file_digest,
    import_legacy,
    item_path,
    load_json,
    manifest,
    narration,
    project_path,
    save_json,
    save_manifest,
    save_scene,
    scene_document,
    scene_versions,
    slug,
    visual_build_state,
    voice_file,
    write,
)

ASSETS = Path(__file__).with_name("studio")
LEGACY = ROOT / "resources/video"
LOCK = RLock()
RENDER_LOCK = RLock()
JOBS: dict[str, dict[str, Any]] = {}
METERS: dict[str, usage.CodexUsage] = {}
MEDIA = AUDIO | {".jpg", ".txt"}
SCENE_STARTER = """from manim import Scene


class StudioScene(Scene):
    def construct(self) -> None:
        # Add the visuals for this scene here.
        self.wait(1)
"""
SCREENS = re.compile(r"/v/[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9-]*(?:/export|/s/[a-z0-9][a-z0-9-]*/(?:script|voice|mix))?")


def now() -> str:
    """Return a timestamp suitable for the activity log.

    Returns:
        A local ISO timestamp.
    """
    return datetime.now().astimezone().isoformat(timespec="seconds")


def media(path: Path | None) -> str:
    """Link to a local media file and include its cache version.

    Returns:
        A versioned browser URL, or an empty string.
    """
    return (
        "/media/" + quote(path.relative_to(ROOT).as_posix()) + f"?v={path.stat().st_mtime_ns}"
        if path and path.is_file()
        else ""
    )


def scene_info(path: Path, ident: str, settings: dict[str, Any]) -> dict[str, Any]:
    """Report the script and derivative status for one scene.

    Returns:
        The scene view model, including media and export blockers.
    """
    home = item_path(path, ident)
    state = scene_versions(path, ident, settings)
    doc = state["document"]
    files = home / "renders"
    visual = files / "preview-480p.mp4"
    voiced = files / "with-voice.mp4"
    vmeta = load_json(visual.with_suffix(".json"))
    ameta = load_json(voiced.with_suffix(".json"))
    visual_current, needs_generation = visual_build_state(home, state)
    voice_current = state["voiceCurrent"]
    talking = state["selected"] is not None or settings["require_voice"]
    combined_current = voiced.is_file() and ameta.get("version") == state["combined"] and (voice_current or not talking)
    artifact = digest([ameta.get("version"), ameta.get("artifact")])
    reviewed = combined_current and state["voice"].get("review") == artifact
    beats = doc["beats"]
    takes = [
        {
            "name": name,
            **meta,
            "url": media(voice_file(home, name)),
            "transcript": media(home / "voice" / (Path(name).stem + ".txt")),
            "selected": name == state["voice"].get("selected"),
        }
        for name, meta in reversed(list(state["voice"].get("takes", {}).items()))
        if voice_file(home, name)
    ]
    repair = repairable(state)
    blockers = []
    if not any(row.get("say") or row.get("show") for row in beats):
        blockers.append({"tab": "script", "message": "Write the scene script"})
    if not visual_current:
        blockers.append({"tab": "script", "message": "Build current visuals"})
    if talking and not voice_current:
        beat_id = state["staleBeats"][0] if state["staleBeats"] else ""
        index = list(state["words"]).index(beat_id) + 1 if beat_id else 0
        blockers.append(
            {
                "tab": "voice",
                "beat": beat_id,
                "message": f"Update narration for beat {index}" if index else "Select a current voice take",
            }
        )
    if not reviewed:
        blockers.append({"tab": "voice", "message": "Review the synced scene"})
    return {
        "id": ident,
        "title": doc["title"],
        "beats": beats,
        "revision": file_digest(home / "scene.md"),
        "editedAt": datetime.fromtimestamp((home / "scene.md").stat().st_mtime).astimezone().isoformat(),
        "code": str((home / "scene.py").relative_to(ROOT)) if (home / "scene.py").is_file() else "",
        "visual": media(visual),
        "poster": media(files / "preview-480p.jpg"),
        "withVoice": media(voiced),
        "visualMeta": vmeta,
        "voiceMeta": ameta,
        "visualCurrent": visual_current,
        "visualNeedsGeneration": needs_generation,
        "voiceCurrent": voice_current,
        "combinedCurrent": combined_current,
        "reviewed": reviewed,
        "reviewVersion": artifact,
        "staleBeats": state["staleBeats"],
        "sync": state["times"],
        "takes": takes,
        "repairBeat": repair,
        "estimated": max(3, round(sum(len(b.get("say", "").split()) for b in beats) / 2.4)),
        "blockers": blockers,
    }


def repairable(state: dict[str, Any]) -> str:
    """Offer a splice only for one edited beat with confirmed take boundaries.

    Returns:
        The beat identifier if a safe splice is available.
    """
    timing = state["voice"].get("sync", {})
    stale = state["staleBeats"]
    if len(stale) != 1 or not timing.get("confirmed") or state["take"].get("order") != list(state["words"]):
        return ""
    return stale[0] if len(state["times"]) == len(state["words"]) and state["selected"] else ""


def video_version(path: Path, plan: dict[str, Any]) -> str:
    """Hash the complete ordered set of inputs used to assemble a video.

    Returns:
        The ordered assembly fingerprint.
    """
    settings = {**DEFAULTS, **plan.get("settings", {})}
    return digest(
        [
            [(ident, scene_versions(path, ident, settings)["combined"]) for ident in plan["scenes"]],
            music.fingerprint(path, music.effective(path, plan)),
            music.channel_version(),
        ]
    )


def music_info(path: Path, plan: dict[str, Any], scenes: list[dict[str, Any]]) -> dict[str, Any]:
    """Attach source labels, track libraries, and listening previews to the project.

    Returns:
        The Studio and video settings for the music editor.
    """
    base = {key: {"value": value} for key, value in music.DEFAULT_MUSIC.items()}
    defaults = music.rows(base, music.studio_values(path), "Built-in default", "Changed for the studio")
    inherited = {key: {**row, "source": "Studio"} for key, row in defaults.items()}
    settings = music.rows(inherited, music.video_values(plan), "Studio", "Video")
    for index, scene in enumerate(scenes):
        ident = scene["id"]
        folder = item_path(path, ident)
        doc = scene_document(folder)
        scene["music"] = music.rows(settings, doc.get("music", {}), "Video", "Scene")
        scene["mixReady"] = (
            scene["combinedCurrent"] if any(take["selected"] for take in scene["takes"]) else scene["visualCurrent"]
        )
        scene["transitionReady"] = bool(index and scene["mixReady"] and scenes[index - 1]["mixReady"])
        for action in ("mix", "transition"):
            audio = folder / "renders" / (action + ".m4a")
            meta = load_json(audio.with_suffix(".json"))
            scene[action] = {
                "url": media(audio),
                "current": audio.is_file()
                and scene[action + "Ready"]
                and meta.get("version") == music.mix_version(path, plan, ident, action == "transition"),
                "chart": meta.get("chart", {}),
            }
    return {
        "studio": defaults,
        "video": settings,
        "revision": file_digest(music.STUDIO_SETTINGS) or "new",
        "tracks": [
            {"value": scope + ":" + file.name, "name": file.name, "scope": scope}
            for scope in ("studio", "video")
            for file in sorted(music.track_directory(path, scope).glob("*"))
            if file.suffix in AUDIO and music.track_path(path, scope + ":" + file.name)
        ],
    }


def update_music(path: Path, plan: dict[str, Any], fields: dict[str, Any]) -> None:
    """Apply a single scoped override or reset without rewriting other settings.

    Raises:
        ValueError: If the setting, scope, or source revision is invalid.
    """
    key = fields.get("key")
    scope, action, scene = fields.get("scope"), fields.get("action"), fields.get("scene")
    if scope not in {"studio", "video", "scene"} or action not in {"set", "reset", "reset-scenes"}:
        raise ValueError("Choose a music scope and action.")
    if key not in music.DEFAULT_MUSIC and not (scope == "scene" and key == "all" and action == "reset"):
        raise ValueError("Choose a music setting.")
    if action == "reset-scenes":
        if scope != "video":
            raise ValueError("Reset scene exceptions from This video.")
        require_revision(path / "video.yaml", fields.get("revision", ""))
        for ident in plan["scenes"]:
            home = item_path(path, ident)
            doc = scene_document(home)
            if key in doc.get("music", {}):
                del doc["music"][key]
                save_scene(home, doc)
        return
    if scope == "studio":
        if fields.get("revision") != (file_digest(music.STUDIO_SETTINGS) or "new"):
            raise ValueError("Studio defaults changed. Reopen Settings before editing.")
        values = music.studio_values(path)
    elif scope == "video":
        require_revision(path / "video.yaml", fields.get("revision", ""))
        values = music.video_values(plan)
    else:
        if not isinstance(scene, str) or scene not in plan["scenes"]:
            raise ValueError("Choose an active scene.")
        home = item_path(path, scene)
        require_revision(home / "scene.md", fields.get("revision", ""))
        doc = scene_document(home)
        values = doc.get("music", {})
    if action == "set":
        values[key] = music.validated(path, scope, key, fields.get("value"))
    elif key == "all":
        values.clear()
    else:
        values.pop(key, None)
    if scope == "studio":
        music.save_studio(music.STUDIO_SETTINGS, values)
    elif scope == "video":
        plan["music"] = values
        for legacy in ("music_mode", "music_file", "music_db"):
            plan.get("settings", {}).pop(legacy, None)
        save_manifest(path, plan)
    else:
        if values:
            doc["music"] = values
        else:
            doc.pop("music", None)
        save_scene(home, doc)


def project_info(path: Path) -> dict[str, Any]:
    """Return the project view model without writing project files.

    Returns:
        The current project view model.
    """
    plan = manifest(path)
    settings = {**DEFAULTS, **plan.get("settings", {})}
    draft = path / "output/draft-480p.mp4"
    final = path / "output" / ("final-720p.mp4" if settings["quality"] == "m" else "final-1080p.mp4")
    scenes = [scene_info(path, ident, settings) for ident in plan["scenes"]]
    draft_meta = load_json(draft.with_suffix(".json"))
    audio_settings = music_info(path, plan, scenes)
    ideas = [
        {"name": file.name, "url": media(file), "transcript": media(file.with_suffix(".txt"))}
        for file in sorted((path / "reference").glob("idea-*"))
        if file.suffix in AUDIO
    ]
    return {
        "id": str(path.relative_to(VIDEOS)),
        "title": plan["title"],
        "goal": plan.get("goal", ""),
        "audience": plan.get("audience", ""),
        "targetLength": plan.get("target_length", ""),
        "notes": plan.get("notes", ""),
        "settings": settings,
        "music": audio_settings,
        "ideas": ideas,
        "revision": file_digest(path / "video.yaml"),
        "scenes": scenes,
        "removed": [
            {"id": item, "title": scene_document(item_path(path, item))["title"]} for item in plan.get("removed", [])
        ],
        "draft": media(draft),
        "draftCurrent": draft_meta.get("version") == video_version(path, plan)
        and draft_meta.get("readyScenes") == draft_ready(scenes, settings),
        "final": media(final),
        "history": [json.loads(line) for line in (path / "activity.log").read_text().splitlines()[-20:]]
        if (path / "activity.log").is_file()
        else [],
    }


def project_cost(path: Path) -> dict[str, Any]:
    """Collect persisted costs and jobs in progress under the Studio lock.

    Returns:
        The live video, scene, and planning usage totals.
    """
    project = str(path.relative_to(VIDEOS))
    history: dict[str, dict[str, Any]] = {}
    activity = path / "activity.log"
    if activity.is_file():
        with activity.open() as log:
            for line in log:
                try:
                    job = json.loads(line)
                except ValueError:
                    continue
                if isinstance(job, dict) and job.get("id"):
                    history[job["id"]] = job
    for ident, job in JOBS.items():
        if job["project"] != project:
            continue
        meter = METERS.get(ident)
        history[ident] = {**job, "llm": meter.report()} if meter is not None else job
    return usage.summary(history.values())


def draft_ready(scenes: list[dict[str, Any]], settings: dict[str, Any]) -> list[str]:
    """Find scenes that a draft can reuse without placeholder cards.

    Returns:
        IDs with a current combined preview or an explicitly silent current preview.
    """
    return [
        row["id"]
        for row in scenes
        if row["combinedCurrent"]
        or (
            not any(take["selected"] for take in row["takes"])
            and not settings["require_voice"]
            and row["visualCurrent"]
        )
    ]


def require_revision(filename: Path, value: str) -> None:
    """Reject a stale edit without overwriting another writer's changes.

    Raises:
        ValueError: If the caller's revision is missing or stale.
    """
    if not value or value != file_digest(filename):
        raise ValueError(
            "This file changed on disk. Your edits are still here. Reopen the latest version before merging."
        )


def save_beat_edit(path: Path, params: dict[str, Any]) -> None:
    """Validate frontend beat IDs and save the editable scene document.

    Raises:
        ValueError: If scene content or beat identities are invalid.
    """
    require_revision(path / "scene.md", params.get("revision", ""))
    doc = scene_document(path)
    if "raw" in params:
        text = params["raw"]
        match = re.match(r"\A---\s*\n(.*?)^---\s*$", text, re.S | re.M)
        if not match:
            raise ValueError("Keep the scene YAML between the two --- markers.")
        edited = yaml.safe_load(match[1])
        if not isinstance(edited, dict):
            raise ValueError("The scene must contain a YAML mapping.")
        params = {**edited, "revision": params["revision"]}
    rows = params.get("beats", [])
    if (
        not isinstance(rows, list)
        or not rows
        or any(not isinstance(row, dict) or not re.fullmatch(r"beat-[a-z0-9]+", str(row.get("id", ""))) for row in rows)
    ):
        raise ValueError("Keep at least one beat with a stable ID.")
    if len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Beat IDs must be unique within the scene.")
    doc.update(
        title=str(params.get("title", "")).strip() or "Untitled scene",
        beats=[{key: str(row.get(key, "")) for key in ("id", "title", "say", "show", "notes")} for row in rows],
    )
    save_scene(path, doc)


def audio_duration(path: Path) -> float:
    """Read take duration with FFprobe.

    Returns:
        The audio duration in seconds.
    """
    from build_video import duration

    return duration(path)


def remember_visual_cues(home: Path, previous: dict[str, Any]) -> None:
    """Record cue provenance for a current preview made by an older Studio."""
    checkpoint = home / "manim.json"
    if not checkpoint.is_file() and visual_build_state(home, previous)[0]:
        save_json(checkpoint, {"cues": previous["cues"]})


def last_take_number(folder: Path, voice: dict[str, Any]) -> int:
    """Read the last assigned narration take number, including legacy takes.

    Returns:
        The highest number saved in metadata or still present in the scene.
    """
    names = set(voice.get("takes", {})) | {entry.name for entry in folder.glob("take-*")}
    numbers = (int(match[1]) for name in names if (match := re.fullmatch(r"take-([0-9]+)\.[^.]+", name)))
    return max(voice.get("lastTakeNumber", 0), max(numbers, default=0))


def recording(path: Path, scene: str, filename: str, payload: bytes, revision: str, beat_id: str) -> dict[str, Any]:
    """Stage a recording with the narration revision used at capture.

    Returns:
        The new take identifier.

    Raises:
        ValueError: If the audio upload or beat replacement is invalid.
    """
    ext = Path(filename).suffix.lower()
    if ext not in AUDIO or not payload:
        raise ValueError("Choose a supported audio or video file.")
    if not scene:
        take = "idea-" + uuid4().hex[:12] + ext
        dest = path / "reference" / take
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(payload)
        return {"take": take}
    home = item_path(path, scene)
    require_revision(home / "scene.md", revision)
    state = scene_versions(path, scene, {**DEFAULTS, **manifest(path).get("settings", {})})
    folder = home / "voice"
    folder.mkdir(exist_ok=True)
    metadata = state["voice"]
    takes = metadata.setdefault("takes", {})
    number = last_take_number(folder, metadata) + 1
    take = f"take-{number:03d}.wav"
    dest = folder / take
    with tempfile.TemporaryDirectory(dir=folder) as temporary:
        src = Path(temporary) / ("input" + ext)
        wav = Path(temporary) / "take.wav"
        src.write_bytes(payload)
        subprocess.run(
            ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", "48000", str(wav)],
            check=True,
            capture_output=True,
            timeout=120,
        )
        if beat_id:
            if beat_id != repairable(state):
                raise ValueError("This take no longer has confirmed boundaries for the edited beat.")
            starts = state["times"]
            index = list(state["words"]).index(beat_id)
            old = state["selected"]
            start = starts[index]
            end = starts[index + 1] if index + 1 < len(starts) else audio_duration(old)
            pieces = []
            filters = ["[0:a]aresample=48000,aformat=channel_layouts=mono[base]"]
            if start > 0.005 and end < audio_duration(old) - 0.005:
                filters[0] = "[0:a]aresample=48000,aformat=channel_layouts=mono,asplit=2[before][after]"
            if start > 0.005:
                incoming = "before" if "asplit" in filters[0] else "base"
                filters.append(f"[{incoming}]atrim=end={start},asetpts=PTS-STARTPTS[p]")
                pieces.append("[p]")
            filters.append("[1:a]afade=t=in:d=0.01,asetpts=PTS-STARTPTS[n]")
            pieces.append("[n]")
            if end < audio_duration(old) - 0.005:
                outgoing = "after" if "asplit" in filters[0] else "base"
                filters.append(f"[{outgoing}]atrim=start={end},asetpts=PTS-STARTPTS[q]")
                pieces.append("[q]")
            if len(pieces) > 1:
                filters.append("".join(pieces) + f"concat=n={len(pieces)}:v=0:a=1[out]")
                splice = Path(temporary) / "splice.wav"
                subprocess.run(
                    [
                        "ffmpeg",
                        "-nostdin",
                        "-v",
                        "error",
                        "-y",
                        "-i",
                        str(old),
                        "-i",
                        str(wav),
                        "-filter_complex",
                        ";".join(filters),
                        "-map",
                        "[out]",
                        str(splice),
                    ],
                    check=True,
                    capture_output=True,
                    timeout=120,
                )
                offset = audio_duration(wav) - (end - start)
                new_starts = starts[: index + 1] + [round(value + offset, 3) for value in starts[index + 1 :]]
                splice.replace(dest)
            else:
                new_starts = [0]
                wav.replace(dest)
            takes[take] = {"note": f"{Path(old.name).stem} + new beat {index + 1}", "starts": new_starts}
        else:
            wav.replace(dest)
            takes[take] = {}
    takes[take].update(
        words=state["words"],
        order=list(state["words"]),
        audio=file_digest(dest),
        created=now(),
        seconds=audio_duration(dest),
    )
    metadata["lastTakeNumber"] = number
    save_json(folder / "voice.json", metadata)
    return {"take": take}


def align_beats(beats: list[dict[str, Any]], words: list[tuple[float, float, str]]) -> tuple[list[float], bool]:
    """Match recorded words to consecutive beat narration.

    Returns:
        Beat start times and whether the internal cuts fall in clear pauses.

    Raises:
        ValueError: If the transcript does not reliably match the beat narration.
    """
    expected: list[str] = []
    boundaries = []
    for row in beats:
        boundaries.append(len(expected))
        expected.extend(re.findall(r"\w+", row.get("say", "").lower()))
    heard = [(word.lower(), start, end) for start, end, text in words for word in re.findall(r"\w+", text)]
    matches = {
        a + index: b + index
        for a, b, length in SequenceMatcher(
            None, expected, [word for word, _, _ in heard], autojunk=False
        ).get_matching_blocks()
        for index in range(length)
    }
    starts = [0.0]
    confirmed = True
    for boundary, end_index in zip(boundaries, [*boundaries[1:], len(expected)], strict=True):
        indexes = [index for index in range(boundary, end_index) if index in matches]
        if not indexes or len(indexes) / max(1, end_index - boundary) < 0.5:
            raise ValueError("The recording did not match every beat. Set the beat starts manually.")
        if boundary:
            match = matches[indexes[0]]
            first_word = heard[match][1]
            preceding_end = heard[match - 1][2] if match else 0
            clean = (
                indexes[0] == boundary and matches.get(boundary - 1) == match - 1 and first_word - preceding_end >= 0.12
            )
            starts.append(round((preceding_end + first_word) / 2 if clean else first_word, 3))
            confirmed &= clean
    if any(right <= left for left, right in zip(starts, starts[1:])):
        raise ValueError("The estimated beat times overlap. Set them manually.")
    return starts, confirmed


def align_preview(snapshot: Path, job: dict[str, Any], work: Path) -> None:
    """Try on-device beat alignment before rendering a narrated preview."""
    from transcribe import phrases, read_words

    scene = job["scene"]
    settings = manifest(snapshot)["settings"]
    state = scene_versions(snapshot, scene, settings)
    beats = state["document"]["beats"]
    if not state["voiceCurrent"] or not settings["fit_voice"] or state["document"].get("pace"):
        return
    if len(beats) < 2 or len(state["times"]) == len(beats):
        return
    audio = work / "speech.wav"
    with LOCK:
        job["phase"] = "aligning"
    try:
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-i",
                str(state["selected"]),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                str(audio),
            ],
            check=True,
            capture_output=True,
            timeout=30,
        )
        words = read_words(audio)
        starts, confirmed = align_beats(beats, words)
    except (OSError, subprocess.SubprocessError, typer.Exit, ValueError) as error:
        with LOCK:
            reason = "On-device speech recognition was unavailable." if isinstance(error, typer.Exit) else str(error)
            job["log"] += f"\nBeat alignment unavailable. Using scene-length pacing. {reason}"
        return
    finally:
        with LOCK:
            job.pop("phase", None)
    take = state["selected"].name
    order = list(state["words"])
    metadata = state["voice"]
    metadata["sync"] = {"take": take, "starts": starts, "order": order, "confirmed": confirmed}
    metadata["takes"][take].update(starts=starts, confirmed=confirmed)
    metadata["review"] = ""
    folder = item_path(snapshot, scene) / "voice"
    save_json(folder / "voice.json", metadata)
    write(
        work / "aligned-transcript.txt",
        "\n".join(f"[{start:.1f} – {end:.1f}]  {text}" for start, end, text in phrases(words)) + "\n",
    )
    with LOCK:
        job["alignmentInput"] = state["combined"]
        job["log"] += "\nMatched the selected take to the scene’s beats."


def run_job(
    path: Path, job: dict[str, Any], params: dict[str, Any], temporary: tempfile.TemporaryDirectory[str]
) -> None:
    """Run one background operation, retaining its input revision and log.

    Raises:
        ValueError: An invalid job input is recorded as a failed job.
    """
    scene, action = job["scene"], job["action"]
    snapshot = Path(temporary.name) / "snapshot"
    work = Path(temporary.name) / "work"
    work.mkdir()
    try:
        if action == "transcribe":
            from transcribe import transcribe_file

            item = item_path(path, scene) / "voice" if scene else path / "reference"
            take = params.get("take", "")
            if Path(take).name != take or not (item / take).is_file():
                raise ValueError("Choose a recording to transcribe.")
            audio = work / "speech.wav"
            subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-i",
                    str(item / take),
                    "-vn",
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    str(audio),
                ],
                check=True,
                capture_output=True,
            )
            transcribe_file(audio, item / Path(take).with_suffix(".txt"))
        elif action == "outline":
            cli = shutil.which("codex")
            if not cli:
                raise ValueError("Codex CLI was not found. Use the copyable prompt with your coding agent.")
            prompt = str(params.get("prompt", "")).strip()
            if not prompt:
                raise ValueError("Enter instructions for Codex.")
            output = work / "proposal.txt"
            command = [
                cli,
                "exec",
                "--json",
                "-s",
                "read-only",
                "-C",
                str(ROOT),
                "--output-last-message",
                str(output),
                prompt,
            ]
            execute(command, job, codex=True)
            (path / "reference").mkdir(exist_ok=True)
            shutil.copy2(output, path / "reference/outline-proposal.txt")
        else:
            if action == "visual" and job["generate"]:
                generate_visual_code(snapshot, job)
            if action == "preview":
                align_preview(snapshot, job, work)
            publish_render(path, snapshot, work, job, action)
        with LOCK:
            job["status"] = "done"
    except (Exception, typer.Exit) as error:
        with LOCK:
            job["status"] = "failed"
            job["log"] = (job["log"] + "\n" + str(error))[-18000:]
    finally:
        with LOCK:
            job["finished"] = now()
            with (path / "activity.log").open("a") as history:
                history.write(json.dumps(job, ensure_ascii=False) + "\n")
        temporary.cleanup()


def execute(command: list[str], job: dict[str, Any], *, codex: bool = False) -> None:
    """Stream command output into the local activity panel.

    Raises:
        ValueError: If the process returns a failure status.
    """
    with subprocess.Popen(
        command,
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        text=True,
        errors="replace",
    ) as process:
        meter = usage.CodexUsage() if codex else None
        if meter:
            with LOCK:
                METERS[job["id"]] = meter
        try:
            if process.stdout:
                for line in process.stdout:
                    with LOCK:
                        message = line
                        if meter and line.startswith("{"):
                            try:
                                event = json.loads(line)
                            except ValueError:
                                pass
                            else:
                                message = meter.event(event)
                        if message:
                            job["log"] = (job["log"] + message)[-18000:]
            if process.wait():
                raise ValueError(f"The job exited with status {process.returncode}. See the log.")
        finally:
            if meter:
                with LOCK:
                    job["llm"] = meter.report(done=True)
                    METERS.pop(job["id"], None)


def generate_visual_code(snapshot: Path, job: dict[str, Any]) -> None:
    """Have Codex implement the saved cues in the isolated scene snapshot.

    Raises:
        ValueError: If the local Codex CLI or a generated scene file is unavailable.
    """
    cli = shutil.which("codex")
    if not cli:
        raise ValueError(
            "Build Visuals needs the Codex CLI to update Manim code. Install or sign in to Codex and retry."
        )
    home = item_path(snapshot, job["scene"])
    doc = scene_document(home)
    beats = [
        {"title": row.get("title", ""), "manim": row.get("show", ""), "notes": row.get("notes", "")}
        for row in doc["beats"]
    ]
    prompt = (
        f"Write or update only scenes/{job['scene']}/scene.py in this temporary video snapshot. "
        f"Use Manim Community with class {doc.get('class', 'StudioScene')}. "
        "Implement the visual instructions below in order, preserving unrelated scene behavior. "
        "Use scenes/common.py if available; the renderer makes a copy next to scene.py. "
        "Mark each beat at its start using self.block() if supported. Otherwise record Manim scene time for each beat "
        "and write JSON with keys blocks and end to the path requested by VIDEO_MARKS. "
        "Respect VIDEO_PACES for holds. Do not edit the script, other scenes, or audio. Studio will render the result."
        f"\n\nSaved visual instructions:\n{json.dumps(beats, ensure_ascii=False, indent=2)}"
    )
    execute([cli, "exec", "--json", "-s", "workspace-write", "-C", str(snapshot), prompt], job, codex=True)
    if not (home / "scene.py").is_file():
        raise ValueError("Codex did not produce a Manim scene. See Activity for the build log.")


def publish_render(path: Path, snapshot: Path, work: Path, job: dict[str, Any], action: str) -> None:
    """Render a frozen snapshot and publish the artifact with its exact input revision."""
    scene = job["scene"]
    settings = manifest(snapshot)["settings"]
    state = scene_versions(snapshot, scene, settings) if scene else None
    file = work / "job.json"
    save_json(
        file,
        {
            "action": action,
            "scene": scene,
            "project": str(snapshot),
            "work": str(work),
            "ready": job["readyScenes"],
            "placeholders": job["placeholders"],
        },
    )
    with RENDER_LOCK:
        execute([sys.executable, "-u", str(ROOT / "tools/studio_render.py"), str(file)], job)
    with LOCK:
        if action in {"mix", "transition"}:
            folder = item_path(path, scene) / "renders"
            folder.mkdir(exist_ok=True)
            (work / "mix.m4a").replace(folder / (action + ".m4a"))
            save_json(
                folder / (action + ".json"),
                {"version": job["mixVersion"], "chart": load_json(work / "mix.json")},
            )
        elif state is not None:
            home = item_path(path, scene)
            if action == "preview" and job.get("alignmentInput"):
                live_plan = manifest(path)
                live = scene_versions(path, scene, {**DEFAULTS, **live_plan.get("settings", {})})
                take = state["selected"]
                folder = home / "voice"
                if (
                    scene not in live_plan["scenes"]
                    or live["combined"] != job["alignmentInput"]
                    or live["selected"] != folder / take.name
                ):
                    job["log"] += "\nNarration inputs changed during rendering. The previous preview was kept."
                    return
                sync = state["voice"]["sync"]
                metadata = live["voice"]
                metadata.update(sync=sync, review="")
                metadata["takes"][take.name].update(starts=sync["starts"], confirmed=sync["confirmed"])
                save_json(folder / "voice.json", metadata)
                (work / "aligned-transcript.txt").replace(folder / (take.stem + ".txt"))
            if action == "visual":
                live_plan = manifest(path)
                if scene not in live_plan["scenes"]:
                    job["log"] += "\nThe scene was removed during the build. Its previous preview was kept."
                    return
                live = scene_versions(path, scene, {**DEFAULTS, **live_plan.get("settings", {})})
                if live["visual"] != job["visualInput"]:
                    job["log"] += "\nVisual inputs changed during the build. Its previous preview was kept."
                    return
                if job["generate"]:
                    write(home / "scene.py", (item_path(snapshot, scene) / "scene.py").read_text())
                save_json(home / "manim.json", {"cues": state["cues"]})
            folder = home / "renders"
            folder.mkdir(exist_ok=True)
            name = "preview-480p" if action == "visual" else "with-voice"
            result = load_json(work / "scene.json")
            result.update(version=state["visual" if action == "visual" else "combined"], artifact=job["id"], time=now())
            if action == "visual":
                result["cues"] = state["cues"]
            (work / "scene.mp4").replace(folder / (name + ".mp4"))
            if action == "visual" and (work / "poster.jpg").is_file():
                (work / "poster.jpg").replace(folder / "preview-480p.jpg")
            save_json(folder / (name + ".json"), result)
        else:
            output = path / "output"
            output.mkdir(exist_ok=True)
            name = (
                "draft-480p" if action == "draft" else ("final-720p" if settings["quality"] == "m" else "final-1080p")
            )
            (work / "video.mp4").replace(output / (name + ".mp4"))
            save_json(
                output / (name + ".json"),
                {
                    "version": video_version(snapshot, manifest(snapshot)),
                    "artifact": job["id"],
                    "time": now(),
                    "readyScenes": job["readyScenes"],
                },
            )


def start_job(path: Path, params: dict[str, Any]) -> dict[str, Any]:
    """Validate availability and snapshot inputs before starting a job.

    Returns:
        The initial job record.

    Raises:
        ValueError: If the request is invalid, its project is busy, or export prerequisites are missing.
    """
    plan = manifest(path)
    action, scene = params.get("action", ""), params.get("scene", "")
    if action not in {"visual", "preview", "draft", "export", "outline", "transcribe", "mix", "transition"}:
        raise ValueError("Unknown Studio job.")
    project = str(path.relative_to(VIDEOS))
    if job_running(project):
        raise ValueError("A job for this video is already running. See Activity.")
    if action in {"visual", "preview", "mix", "transition"} and scene not in plan["scenes"]:
        raise ValueError("Choose a scene before building.")
    if action == "preview" and not (item_path(path, scene) / "scene.py").is_file():
        raise ValueError("Build the Manim code before rendering a preview.")
    needs_generation = False
    visual_input = ""
    if action == "visual":
        versions = scene_versions(path, scene, {**DEFAULTS, **plan.get("settings", {})})
        visual_input = versions["visual"]
        current, needs_generation = visual_build_state(item_path(path, scene), versions)
        if current:
            return {"status": "current", "action": action}
    info = project_info(path) if action in {"draft", "export", "mix", "transition"} else None
    if action in {"mix", "transition"} and info:
        item = next(row for row in info["scenes"] if row["id"] == scene)
        if not item[action + "Ready"]:
            raise ValueError("Build current previews for the scenes you want to hear.")
        if item[action]["current"]:
            return {"status": "current", "action": action}
    if action == "export" and (not info or not info["scenes"] or any(row["blockers"] for row in info["scenes"])):
        raise ValueError("Finish the export checklist before exporting.")
    temporary = tempfile.TemporaryDirectory(dir=path, prefix=".studio-job-")
    try:
        snapshot = Path(temporary.name) / "snapshot"
        snapshot.mkdir()
        save_manifest(snapshot, {**plan, "settings": {**DEFAULTS, **plan.get("settings", {})}})
        music.save_studio(snapshot / music.SNAPSHOT_SETTINGS, music.studio_values(path))
        shutil.copytree(
            path / "scenes",
            snapshot / "scenes",
            ignore=shutil.ignore_patterns(
                "__pycache__", "renders" if action not in {"draft", "mix", "transition"} else "__never__"
            ),
        )
        if (path / "music").is_dir():
            shutil.copytree(path / "music", snapshot / "music")
        if action in {"draft", "export", "mix", "transition"} and (VIDEOS / "music").is_dir():
            shutil.copytree(VIDEOS / "music", snapshot / ".studio-tracks")
        job = {
            "id": uuid4().hex,
            "project": project,
            "scene": scene,
            "action": action,
            "status": "running",
            "log": "",
            "started": now(),
            "placeholders": bool(params.get("placeholders", True)),
            "readyScenes": draft_ready(info["scenes"], info["settings"]) if info else [],
            "mixVersion": music.mix_version(snapshot, plan, scene, action == "transition")
            if action in {"mix", "transition"}
            else "",
            "generate": needs_generation,
            "visualInput": visual_input,
        }
        JOBS[job["id"]] = job
        Thread(target=run_job, args=(path, job, params, temporary), daemon=True).start()
        return job.copy()
    except BaseException:
        temporary.cleanup()
        raise


def job_running(project: str) -> bool:
    """Check whether the project already has a running job.

    Returns:
        True when a job is running for the project.
    """
    return any(item["project"] == project and item["status"] == "running" for item in JOBS.values())


def remove_voice_take(home: Path, voice: dict[str, Any], take: str) -> None:
    """Remove a take, its transcript, and any selection or review of that take.

    Raises:
        ValueError: If the take does not belong to the scene.
        OSError: If the deletion or metadata update fails.
    """
    audio = voice_file(home, take)
    if not audio or take not in voice.get("takes", {}):
        raise ValueError("Choose a narration take from this scene.")
    transcript = audio.with_suffix(".txt")
    folder = home / "voice"
    voice["lastTakeNumber"] = last_take_number(folder, voice)
    voice["takes"].pop(take)
    if voice.get("selected") == take:
        voice.update(selected="", review="", sync={})
    elif voice.get("sync", {}).get("take") == take:
        voice["sync"] = {}
    with tempfile.TemporaryDirectory(dir=folder, prefix=".delete-") as temporary:
        moved = []
        try:
            for original in (audio, transcript):
                if original.is_file():
                    staged = original.replace(Path(temporary) / original.name)
                    moved.append((staged, original))
            save_json(folder / "voice.json", voice)
        except OSError:
            for staged, original in reversed(moved):
                staged.replace(original)
            raise


class StudioHandler(BaseHTTPRequestHandler):
    """Serve the Studio app, its project API, and range-enabled local media."""

    @property
    def host(self) -> str:
        """The exact host accepted by this loopback server."""
        address = self.server.server_address
        assert isinstance(address, tuple)
        return f"127.0.0.1:{address[1]}"

    def send_json(self, value: object, status: HTTPStatus = HTTPStatus.OK) -> None:
        """Send a JSON response.

        Args:
            value: Serializable body.
            status: HTTP response status.
        """
        data = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_file(self, path: Path) -> None:
        """Serve an asset or byte range for a browser media player.

        Args:
            path: File to send.
        """
        if not path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        with path.open("rb") as stream:
            stream.seek(0, 2)
            size = stream.tell()
            start, end = 0, size - 1
            requested = self.headers.get("Range")
            if requested:
                match = re.fullmatch(r"bytes=(\d*)-(\d*)", requested)
                if match and match[1]:
                    start = int(match[1])
                    end = min(end, int(match[2])) if match[2] else end
                elif match and match[2]:
                    start = max(0, size - int(match[2]))
                else:
                    start = size
                if not 0 <= start <= end:
                    self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
            self.send_response(HTTPStatus.PARTIAL_CONTENT if requested else HTTPStatus.OK)
            self.send_header("Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(end - start + 1))
            if requested:
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.end_headers()
            stream.seek(start)
            remaining = end - start + 1
            while remaining:
                data = stream.read(min(remaining, 128 * 1024))
                if not data:
                    break
                self.wfile.write(data)
                remaining -= len(data)

    def do_GET(self) -> None:
        """Read a project, media, or an application route."""
        if self.headers.get("Host") != self.host:
            self.send_error(HTTPStatus.FORBIDDEN)
            return
        url = urlsplit(self.path)
        query = parse_qs(url.query)
        try:
            if url.path == "/api/projects":
                current = {str(p.parent.relative_to(VIDEOS)) for p in VIDEOS.glob("*/*/video.yaml")}
                legacy = {str(p.parent.relative_to(LEGACY)) for p in LEGACY.glob("*/*/script.md")}
                self.send_json([{"id": name, "imported": name in current} for name in sorted(current | legacy)])
            elif url.path == "/api/project":
                with LOCK:
                    self.send_json(project_info(project_path(query.get("id", [""])[0])))
            elif url.path == "/api/cost":
                with LOCK:
                    self.send_json(project_cost(project_path(query.get("id", [""])[0])))
            elif url.path == "/api/jobs":
                with LOCK:
                    self.send_json([job.copy() for job in list(JOBS.values())[-30:]])
            elif url.path == "/api/source":
                home = item_path(project_path(query.get("id", [""])[0]), query.get("scene", [""])[0])
                name = "scene.py" if query.get("kind", [""])[0] == "code" else "scene.md"
                source = home / name
                text = SCENE_STARTER if name == "scene.py" and not source.is_file() else source.read_text()
                self.send_json({"source": text, "revision": file_digest(source)})
            elif url.path == "/api/proposal":
                path = project_path(query.get("id", [""])[0]) / "reference/outline-proposal.txt"
                self.send_json({"proposal": path.read_text() if path.is_file() else ""})
            elif url.path.startswith("/media/"):
                path = (ROOT / unquote(url.path.removeprefix("/media/"))).resolve()
                if (
                    path.is_relative_to(VIDEOS.resolve())
                    and path.suffix in MEDIA
                    and not any(part.startswith(".") for part in path.relative_to(VIDEOS).parts)
                ):
                    self.send_file(path)
                else:
                    self.send_error(HTTPStatus.NOT_FOUND)
            elif url.path in {"/", "/studio.js", "/studio.css"} or SCREENS.fullmatch(url.path):
                self.send_file(ASSETS / (url.path[1:] if url.path in {"/studio.js", "/studio.css"} else "index.html"))
            else:
                self.send_error(HTTPStatus.NOT_FOUND)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except (ValueError, OSError, yaml.YAMLError) as error:
            self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)

    def do_POST(self) -> None:
        """Accept writes from the local Studio origin.

        Raises:
            ValueError: If the request is empty or above the upload limit. The handler reports the error to the browser.
        """
        if self.headers.get("Host") != self.host or self.headers.get("Origin") != f"http://{self.host}":
            self.send_error(HTTPStatus.FORBIDDEN)
            return
        url = urlsplit(self.path)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            upload = url.path in {"/api/take", "/api/music"}
            if not 0 < length <= (150 * 1024 * 1024 if upload else 1024 * 1024):
                raise ValueError("The request is empty or exceeds the upload limit.")
            body = self.rfile.read(length)
            fields = {key: values[0] for key, values in parse_qs(url.query).items()} if upload else json.loads(body)
            with LOCK:
                result = self.mutate(url.path, fields, body)
            self.send_json(result)
        except (ValueError, OSError, yaml.YAMLError, subprocess.SubprocessError) as error:
            self.send_json({"error": str(error)}, HTTPStatus.BAD_REQUEST)

    def mutate(self, route: str, fields: dict[str, Any], body: bytes) -> dict[str, Any]:
        """Save project inputs or start work that uses a snapshot of them.

        Returns:
            The operation's result.

        Raises:
            ValueError: If the mutation is invalid or depends on stale or missing inputs.
        """
        ident = fields.get("id", "")
        path = project_path(ident)
        if route == "/api/create":
            create(path, fields.get("title") or path.name.replace("-", " ").title())
            return {"id": ident}
        if route == "/api/import":
            import_legacy(ident)
            return {"id": ident}
        plan = manifest(path)
        settings = {**DEFAULTS, **plan.get("settings", {})}
        scene = fields.get("scene", "")
        if route == "/api/job":
            return start_job(path, fields)
        if route == "/api/take":
            return recording(
                path, scene, fields.get("filename", ""), body, fields.get("revision", ""), fields.get("beat", "")
            )
        if route == "/api/music-settings":
            update_music(path, plan, fields)
            return {"ok": True}
        if route == "/api/music":
            suffix = Path(fields.get("filename", "")).suffix.lower()
            if suffix not in AUDIO:
                raise ValueError("Choose an audio track.")
            scope = fields.get("scope", "video")
            if scope not in {"studio", "video"}:
                raise ValueError("Choose a track library.")
            folder = music.track_directory(path, scope)
            folder.mkdir(exist_ok=True)
            name = slug(Path(fields["filename"]).stem) + "-" + uuid4().hex[:6] + suffix
            filename = folder / name
            filename.write_bytes(body)
            try:
                probe = subprocess.run(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-select_streams",
                        "a:0",
                        "-show_entries",
                        "stream=codec_type",
                        "-of",
                        "csv=p=0",
                        str(filename),
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                if not probe.stdout.strip():
                    raise ValueError("The track has no audio stream.")
            except (ValueError, subprocess.SubprocessError, OSError):
                filename.unlink(missing_ok=True)
                raise ValueError("Choose a readable audio track.") from None
            return {"name": name, "value": scope + ":" + name}
        if route == "/api/plan":
            require_revision(path / "video.yaml", fields.get("revision", ""))
            for key in ("title", "goal", "audience", "target_length", "notes"):
                if key in fields:
                    plan[key] = str(fields[key])
            if "settings" in fields:
                values = {**settings, **{key: value for key, value in fields["settings"].items() if key in DEFAULTS}}
                if values["quality"] not in {"m", "h"}:
                    raise ValueError("Choose a valid resolution.")
                for key in ("voice_db", "lead", "tail", "hold_scale"):
                    if not math.isfinite(float(values[key])):
                        raise ValueError("Timing and audio levels must be finite numbers.")
                    values[key] = float(values[key])
                if values["hold_scale"] != settings["hold_scale"]:
                    for scene_id in plan["scenes"]:
                        home = item_path(path, scene_id)
                        if not (home / "manim.json").is_file():
                            remember_visual_cues(home, scene_versions(path, scene_id, settings))
                plan["settings"] = {
                    key: value
                    for key, value in values.items()
                    if key not in {"music_mode", "music_file", "music_db"} or key in plan.get("settings", {})
                }
            save_manifest(path, plan)
            return {"revision": file_digest(path / "video.yaml")}
        if route == "/api/organize":
            action = fields.get("action", "")
            if action in {"add", "duplicate"}:
                doc = (
                    scene_document(item_path(path, scene))
                    if action == "duplicate"
                    else {"title": fields.get("title", "Untitled scene"), "class": "StudioScene", "beats": [beat()]}
                )
                if action == "duplicate":
                    doc["title"] += " (copy)"
                    doc["beats"] = [{**row, "id": beat()["id"]} for row in doc["beats"]]
                    doc["class"] = "StudioScene"
                scene = slug(doc["title"]) + "-" + uuid4().hex[:7]
                save_scene(item_path(path, scene), doc)
                plan["scenes"].append(scene)
            elif action == "restore" and scene in plan.get("removed", []):
                plan["removed"].remove(scene)
                index = plan.get("removed_positions", {}).pop(scene, len(plan["scenes"]))
                plan["scenes"].insert(index, scene)
            elif action == "remove" and scene in plan["scenes"]:
                plan.setdefault("removed_positions", {})[scene] = plan["scenes"].index(scene)
                plan["scenes"].remove(scene)
                plan.setdefault("removed", []).append(scene)
            elif action == "order":
                order = fields.get("order", [])
                if sorted(order) != sorted(plan["scenes"]):
                    raise ValueError("Scene order changed in another tab.")
                plan["scenes"] = order
            else:
                raise ValueError("Choose an active scene.")
            save_manifest(path, plan)
            return {"scene": scene}
        if scene not in plan["scenes"]:
            raise ValueError("Choose an active scene.")
        home = item_path(path, scene)
        if route == "/api/scene":
            checkpoint = home / "manim.json"
            before = scene_versions(path, scene, settings) if not checkpoint.is_file() else None
            save_beat_edit(home, fields)
            if before:
                remember_visual_cues(home, before)
            return {"revision": file_digest(home / "scene.md")}
        if route == "/api/code":
            if (home / "scene.py").is_file():
                require_revision(home / "scene.py", fields.get("revision", ""))
            content = str(fields.get("code", ""))
            try:
                compile(content, "scene.py", "exec")
            except SyntaxError as error:
                raise ValueError(f"Manim code has a syntax error on line {error.lineno}: {error.msg}") from error
            write(home / "scene.py", content)
            save_json(home / "manim.json", {"cues": scene_versions(path, scene, settings)["cues"]})
            return {"revision": file_digest(home / "scene.py")}
        if route == "/api/voice":
            action = fields.get("action", "")
            if action in {"select", "delete"} and job_running(ident):
                raise ValueError("Wait for the current Studio job before changing takes.")
            state = scene_versions(path, scene, settings)
            voice = state["voice"]
            take = fields.get("take", "")
            if action == "delete":
                remove_voice_take(home, voice, take)
                return {"ok": True}
            if action == "select" and take in voice.get("takes", {}) and voice_file(home, take):
                previous = voice.copy()
                voice["selected"] = take
                voice["review"] = ""
                chosen = voice["takes"][take]
                same_order = chosen.get("order") == list(state["words"])
                starts = chosen.get("starts", []) if same_order else []
                voice["sync"] = {
                    "take": take,
                    "starts": starts,
                    "order": list(state["words"]),
                    "confirmed": bool(starts and chosen.get("confirmed")),
                }
                voice_path = home / "voice/voice.json"
                save_json(voice_path, voice)
                job = None
                if (home / "scene.py").is_file():
                    try:
                        job = start_job(path, {"scene": scene, "action": "preview"})
                    except (OSError, RuntimeError, ValueError) as error:
                        save_json(voice_path, previous)
                        raise ValueError(f"Could not start the narrated preview: {error}") from error
                return {"ok": True, "job": job}
            elif action == "sync" and state["selected"]:
                starts = [float(value) for value in fields.get("starts", [])]
                seconds = audio_duration(state["selected"])
                if starts and (
                    len(starts) != len(state["words"])
                    or starts[0] != 0
                    or any(not math.isfinite(value) or value < 0 or value >= seconds for value in starts)
                    or any(right <= left for left, right in zip(starts, starts[1:]))
                ):
                    raise ValueError("Enter one increasing start time per beat, starting with 0 and inside the take.")
                voice["sync"] = {
                    "take": state["selected"].name,
                    "starts": starts,
                    "order": list(state["words"]),
                    "confirmed": bool(starts and fields.get("confirmed")),
                }
                voice["takes"][state["selected"].name].update(starts=starts, confirmed=voice["sync"]["confirmed"])
                voice["review"] = ""
            elif action == "review":
                info = scene_info(path, scene, settings)
                if not info["combinedCurrent"] or info["reviewVersion"] != fields.get("version"):
                    raise ValueError("Build and watch a current synced preview before reviewing it.")
                voice["review"] = info["reviewVersion"] if fields.get("reviewed") else ""
            else:
                raise ValueError("Choose a take or enter sync timing.")
            save_json(home / "voice/voice.json", voice)
            return {"ok": True}
        raise ValueError("Unknown action.")


app = typer.Typer(add_completion=False)


@app.command()
def serve(port: int = 8874) -> None:
    """Start Studio on the loopback interface."""
    with ThreadingHTTPServer(("127.0.0.1", port), StudioHandler) as server:
        typer.echo(f"Unboxing ML Studio at http://127.0.0.1:{server.server_port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


@app.command("import")
def migrate(project: str) -> None:
    """Copy one legacy project into the Studio library."""
    typer.echo(import_legacy(project))


if __name__ == "__main__":
    app()
