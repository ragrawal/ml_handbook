"""Project files and revision tracking for the scene-based video studio."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import tempfile
import tomllib
from pathlib import Path
from typing import Any
from uuid import uuid4

import yaml  # type: ignore[import-untyped]
from script import parse

ROOT = Path(__file__).resolve().parents[1]
VIDEOS = ROOT / "videos"
VIDEO_ID = re.compile(r"[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9-]*")
ITEM_ID = re.compile(r"[a-z0-9][a-z0-9-]*")
AUDIO = {".wav", ".mp3", ".m4a", ".aiff", ".flac", ".ogg", ".webm", ".mp4", ".mov"}
DEFAULTS = {
    "music_mode": "channel",
    "music_file": "",
    "music_db": -14,
    "voice_db": 0,
    "lead": 0.5,
    "tail": 1,
    "fit_voice": True,
    "hold_scale": 1,
    "quality": "h",
    "require_voice": True,
}


def write(path: Path, content: str) -> None:
    """Replace one text file atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        file.write(content)
        temp = Path(file.name)
    temp.replace(path)


def save_json(path: Path, value: object) -> None:
    """Write a JSON document atomically."""
    write(path, json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def load_json(path: Path) -> dict[str, Any]:
    """Read selection or artifact metadata, with an empty default.

    Returns:
        The saved object, or an empty dictionary.
    """
    return json.loads(path.read_text()) if path.is_file() else {}


def digest(value: object) -> str:
    """Return a deterministic fingerprint of artifact inputs."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def file_digest(path: Path | None) -> str:
    """Fingerprint file contents, with an empty value for missing files.

    Returns:
        The content fingerprint or an empty string.
    """
    if not path or not path.is_file():
        return ""
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def slug(value: str) -> str:
    """Turn a title into a stable, URL-compatible name.

    Returns:
        A filesystem-safe slug.
    """
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:65] or "scene"


def project_path(project: str) -> Path:
    """Resolve a validated video identifier inside the Studio library.

    Returns:
        The video directory.

    Raises:
        ValueError: If the video identifier is invalid or resolves outside the library.
    """
    if not VIDEO_ID.fullmatch(project):
        raise ValueError("Use a project name such as language-model/01-text-into-numbers.")
    path = VIDEOS / project
    if not path.resolve().is_relative_to(VIDEOS.resolve()):
        raise ValueError("The video is outside the Studio library.")
    return path


def item_path(project: Path, scene: str) -> Path:
    """Resolve a validated scene identifier.

    Returns:
        The scene directory.

    Raises:
        ValueError: If the scene identifier is invalid or resolves outside its project.
    """
    path = project / "scenes" / scene
    if not ITEM_ID.fullmatch(scene) or not path.resolve().is_relative_to((project / "scenes").resolve()):
        raise ValueError("Invalid scene.")
    return path


def manifest(path: Path) -> dict[str, Any]:
    """Load the ordered scene list and video plan.

    Returns:
        The video manifest.

    Raises:
        ValueError: If the manifest is missing or does not contain a scene list.
    """
    filename = path / "video.yaml"
    if not filename.is_file():
        raise ValueError("Create or import this video first.")
    value = yaml.safe_load(filename.read_text())
    if not isinstance(value, dict) or not isinstance(value.get("scenes"), list):
        raise ValueError("video.yaml must contain a scene list.")
    return value


def save_manifest(path: Path, value: dict[str, Any]) -> None:
    """Save the video plan and scene ordering."""
    write(path / "video.yaml", yaml.safe_dump(value, sort_keys=False, allow_unicode=True))


def scene_document(path: Path) -> dict[str, Any]:
    """Read the YAML front matter in the scene’s Markdown source.

    Returns:
        The parsed scene source.

    Raises:
        ValueError: If the scene source does not contain its expected front matter and beats.
    """
    text = (path / "scene.md").read_text()
    match = re.match(r"\A---\s*\n(.*?)^---\s*$", text, re.S | re.M)
    if not match:
        raise ValueError(f"{path.name}/scene.md needs YAML front matter.")
    value = yaml.safe_load(match[1])
    if not isinstance(value, dict) or not isinstance(value.get("beats"), list):
        raise ValueError(f"{path.name}/scene.md needs a beats list.")
    return value


def save_scene(path: Path, value: dict[str, Any]) -> None:
    """Save the beat script as Markdown with structured front matter."""
    write(path / "scene.md", "---\n" + yaml.safe_dump(value, sort_keys=False, allow_unicode=True) + "---\n")


def beat(title: str = "") -> dict[str, str]:
    """Create a beat with an identity independent of display order.

    Returns:
        A blank beat with its generated identifier.
    """
    return {"id": "beat-" + uuid4().hex[:12], "title": title, "say": "", "show": "", "notes": ""}


def create(path: Path, title: str) -> None:
    """Create an empty canonical project."""
    path.mkdir(parents=True, exist_ok=False)
    (path / "scenes").mkdir()
    save_manifest(
        path,
        {
            "title": title,
            "goal": "",
            "audience": "",
            "target_length": "",
            "notes": "",
            "scenes": [],
            "removed": [],
            "settings": {key: value for key, value in DEFAULTS.items() if not key.startswith("music_")},
            "music": {},
        },
    )


def voice_file(path: Path, name: str) -> Path | None:
    """Return a valid take file in a scene's voice folder.

    Returns:
        The take's path when it is available.
    """
    candidate = path / "voice" / name
    return candidate if Path(name).name == name and candidate.suffix in AUDIO and candidate.is_file() else None


def narration(beats: list[dict[str, Any]]) -> dict[str, str]:
    """Fingerprint each beat's spoken words.

    Returns:
        A mapping from stable beat IDs to narration fingerprints.
    """
    return {row["id"]: digest(" ".join(row.get("say", "").split())) for row in beats}


def scene_versions(project: Path, name: str, settings: dict[str, Any]) -> dict[str, Any]:
    """Compute independent visual, voice, and combined artifact revisions.

    Returns:
        Artifact fingerprints, input data, and current voice state.
    """
    path = item_path(project, name)
    doc = scene_document(path)
    beats = doc["beats"]
    voice = load_json(path / "voice/voice.json")
    selected = voice_file(path, voice.get("selected", ""))
    takes = voice.get("takes", {})
    chosen = takes.get(voice.get("selected", ""), {})
    words = narration(beats)
    old_words = chosen.get("words", {})
    order = list(words)
    stale = [key for key in order if words[key] != old_words.get(key)]
    voice_current = bool(
        selected and not stale and chosen.get("order") == order and chosen.get("audio") == file_digest(selected)
    )
    instructions = [(row["id"], row.get("show", ""), row.get("notes", "")) for row in beats]
    motion = {key: settings.get(key) for key in ("hold_scale",)}
    if doc.get("pace") is not None:
        motion["pace"] = doc["pace"]
    visual = digest(
        [
            instructions,
            file_digest(path / "scene.py"),
            {file.name: file_digest(file) for file in (project / "scenes").glob("*.py")},
            file_digest(project / "scenes" / "assets.json"),
            motion,
        ]
    )
    voice_rev = digest([file_digest(selected), list(words.items())])
    timing = voice.get("sync", {})
    times = (
        timing.get("starts", []) if timing.get("take") == voice.get("selected") and timing.get("order") == order else []
    )
    combined = digest(
        [visual, voice_rev, times, {k: settings.get(k) for k in ("fit_voice", "lead", "tail", "voice_db")}]
    )
    return {
        "document": doc,
        "cues": digest(instructions),
        "visual": visual,
        "combined": combined,
        "voiceCurrent": voice_current,
        "staleBeats": stale if selected else [],
        "selected": selected,
        "voice": voice,
        "words": words,
        "times": times,
        "take": chosen,
    }


def visual_build_state(home: Path, versions: dict[str, Any]) -> tuple[bool, bool]:
    """Decide whether a visual build needs code generation or just rendering.

    Returns:
        Whether the existing preview is current and whether the Manim code needs regeneration.
    """
    preview = home / "renders/preview-480p.mp4"
    metadata = load_json(preview.with_suffix(".json"))
    code_exists = (home / "scene.py").is_file()
    current = code_exists and preview.is_file() and metadata.get("version") == versions["visual"]
    known_cues = load_json(home / "manim.json").get("cues", metadata.get("cues"))
    # Earlier Studio versions wrote the full visual fingerprint but not the separate cue checksum.
    if known_cues is None and current:
        known_cues = versions["cues"]
    needs_generation = not code_exists or known_cues != versions["cues"]
    return current and not needs_generation, needs_generation


def copy_if_present(source: Path, dest: Path) -> None:
    """Copy a legacy artifact and preserve its original timestamp."""
    if source.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)


def import_legacy(project: str) -> Path:
    """Copy an older project into the scene-folder layout without deleting sources.

    Returns:
        The canonical copy of the project.
    """
    target = project_path(project)
    if (target / "video.yaml").is_file():
        return target
    res = ROOT / "resources/video" / project
    text = (res / "script.md").read_text()
    assets = ROOT / "scenes" / project
    output = ROOT / "build/video" / project
    data = tomllib.loads((res / "video.toml").read_text()) if (res / "video.toml").is_file() else {}
    overrides = load_json(res / "production.json")
    config = {**DEFAULTS, **{key: value for key, value in {**data, **overrides}.items() if key in DEFAULTS}}
    title = re.search(r"^# (.+)$", text, re.M)
    goal = re.search(r"^## (?:Outline|About this video[^\n]*)\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    headings = {
        int(n): (t.strip(), removed)
        for removed, n, t in re.findall(r"^## (Scene|Removed scene) (\d+):([^\n]*)", text, re.M)
    }
    scripts = parse(re.sub(r"^## Removed scene ", "## Scene ", text, flags=re.M))
    code = {int(file.stem[1:3]): file for file in sorted(assets.glob("s[0-9][0-9]_*.py"))}
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".import-") as directory:
        path = Path(directory) / "video"
        create(path, title[1] if title else target.name.replace("-", " ").title())
        plan = manifest(path)
        plan.pop("music", None)
        plan.update(goal=goal[1].strip() if goal else "", settings=config, legacyProject=project)
        copy_if_present(res / "script.md", path / "reference/legacy-script.md")
        copy_if_present(res / "video.toml", path / "reference/legacy-video.toml")
        for helper in assets.glob("*.py"):
            if helper not in code.values():
                copy_if_present(helper, path / "scenes" / helper.name)
        for folder in ("music",):
            if (res / folder).is_dir():
                shutil.copytree(res / folder, path / folder)
        for number in sorted(headings.keys() | code.keys()):
            py = code.get(number)
            legacy_name = py.stem[1:] if py else f"{number:02d}_scene"
            name, status = headings.get(number, (legacy_name[3:].replace("_", " ").title(), "Scene"))
            ident = f"{slug(name)}-{number:02d}"
            scene = item_path(path, ident)
            rows = [
                {
                    **beat(block.name),
                    "say": block.text,
                    "show": "\n\n".join(block.cues),
                    "notes": "\n\n".join(block.notes),
                }
                for block in scripts.get(number, [])
            ] or [beat()]
            for position, row in enumerate(rows, 1):
                row["id"] = f"beat-{position:02d}"
            cls = "".join(word.title() for word in legacy_name[3:].split("_")) if py else "StudioScene"
            save_scene(
                scene, {"title": name, "class": cls, "beats": rows, "pace": data.get("pace", {}).get(legacy_name)}
            )
            if py:
                copy_if_present(py, scene / "scene.py")
            takes = {}
            selection = sorted((res / "voice").glob(f"{legacy_name}.*"), key=lambda item: item.stat().st_mtime)
            for index, original in enumerate(selection, 1):
                take = f"take-{index:03d}{original.suffix}"
                copy_if_present(original, scene / "voice" / take)
                takes[take] = {
                    "words": narration(rows),
                    "order": [row["id"] for row in rows],
                    "audio": file_digest(original),
                }
            selected = next(reversed(takes), "")
            if selected:
                starts = data.get("sync", {}).get(legacy_name, [])
                save_json(
                    scene / "voice/voice.json",
                    {
                        "selected": selected,
                        "takes": takes,
                        "sync": {"take": selected, "order": [row["id"] for row in rows], "starts": starts},
                    },
                )
                copy_if_present(
                    output / "transcripts" / f"{legacy_name}.txt", scene / "voice" / (Path(selected).stem + ".txt")
                )
            for filename, source in {
                "preview-480p.mp4": output / "visual" / f"{legacy_name}.mp4",
                "preview-480p.jpg": output / "visual" / f"{legacy_name}.jpg",
                "preview-480p.marks.json": output / "visual" / f"{legacy_name}.marks.json",
                "with-voice.mp4": output / "preview" / f"{legacy_name}.mp4",
            }.items():
                copy_if_present(source, scene / "renders" / filename)
            # Imported files can be played, but their input versions were not recorded.
            plan["removed" if status == "Removed scene" else "scenes"].append(ident)
        copy_if_present(output / "draft.mp4", path / "output/draft-480p.mp4")
        copy_if_present(
            output / "final.mp4", path / "output" / f"final-{'720p' if config['quality'] == 'm' else '1080p'}.mp4"
        )
        for idea_file in (output / "takes").glob("idea-*"):
            copy_if_present(idea_file, path / "reference" / idea_file.name)
        save_manifest(path, plan)
        path.rename(target)
    return target
