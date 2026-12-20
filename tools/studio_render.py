"""Run isolated Manim and FFmpeg jobs for Studio projects."""

import json
import shutil
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

import build_video as video
import studio_music as music
from studio_projects import item_path, manifest, save_json, scene_versions


def render_scene(project: Path, name: str, quality: str, work: Path, with_voice: bool) -> Path:
    """Render a scene snapshot and write its clip and beat marks.

    Returns:
        The generated clip path.
    """
    source = item_path(project, name)
    settings = manifest(project)["settings"]
    state = scene_versions(project, name, settings)
    doc = state["document"]
    work.mkdir(parents=True, exist_ok=True)
    code = work / "scene.py"
    shutil.copy2(source / "scene.py", code)
    for asset in (project / "scenes").iterdir():
        if asset.is_file() and asset.suffix == ".py":
            shutil.copy2(asset, work / asset.name)
    audio = state["selected"] if with_voice else None
    cfg = video.Config(
        rel="studio",
        music_db=settings["music_db"],
        lead=settings["lead"],
        tail=settings["tail"],
        pace={},
        sync={name: state["times"]} if state["times"] else {},
        voice_db=settings["voice_db"],
    )
    scene_class = doc.get("class", "StudioScene")
    fps = video.QUALITY[quality][1]
    scale = float(doc.get("pace") or settings["hold_scale"])
    pace = [scale]
    timing = "fixed" if audio else None
    if audio and settings["fit_voice"] and not doc.get("pace"):
        timing = "scene"
        calibs = []
        for multiplier in (1, 2):
            marks = work / f"calibrate-{multiplier}.json"
            clip = video.render_manim(code, scene_class, "l", work / f"calibrate-{multiplier}", multiplier, marks)
            seen = json.loads(marks.read_text()) if marks.is_file() else {"blocks": [], "end": 0}
            calibs.append(video.Calib(video.duration(clip), seen["blocks"], seen["end"]))
        one, two = calibs
        length = video.duration(audio)
        if state["times"] and len(one.blocks) == len(state["times"]):
            pace = video.fit_blocks(cfg, name, length, one, two)
            timing = "beats"
        elif two.length - one.length > 0.5:
            hold = two.length - one.length
            pace = [max(0.3, min(video.MAX_PACE, (length + cfg.lead + cfg.tail - one.length + hold) / hold))]
    marks = work / "render.marks.json"
    clip = video.render_manim(code, scene_class, quality, work / "media", pace, marks)
    out = work / "scene.mp4"
    video.make_segment(cfg, clip, audio, out, fps)
    starts = json.loads(marks.read_text())["blocks"] if marks.is_file() else []
    save_json(
        work / "scene.json",
        {"duration": video.duration(out), "starts": starts, "beatIds": list(state["words"]), "timing": timing},
    )
    print(f"{doc['title']}: {video.duration(out):.1f}s", flush=True)
    return out


def placeholder(title: str, seconds: float, work: Path) -> Path:
    """Create a draft-only card with the scene title and planned duration.

    Returns:
        The rendered placeholder clip.
    """
    work.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGB", (854, 480), "#192923")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=30)
    words = title.split()
    lines, current = [], ""
    for word in words:
        candidate = (current + " " + word).strip()
        if current and draw.textlength(candidate, font=font) > 710:
            lines.append(current)
            current = word
        else:
            current = candidate
    lines.append(current)
    draw.text((427, 174), "UNFINISHED SCENE", fill="#b7d9be", font=font, anchor="mm")
    draw.multiline_text((427, 238), "\n".join(lines[:4]), fill="#ffffff", font=font, anchor="ma", align="center")
    image, output = work / "placeholder.png", work / "placeholder.mp4"
    canvas.save(image)
    video.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-loop",
            "1",
            "-framerate",
            "15",
            "-i",
            str(image),
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=48000:cl=stereo",
            "-t",
            str(seconds),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(output),
        ]
    )
    return output


def produce(project: Path, target: str, name: str, work: Path, ready: list[str], use_cards: bool) -> None:
    """Render one preview or assemble a video from an immutable project snapshot.

    Raises:
        ValueError: If an unfinished scene has no draft placeholder.
    """
    if target in {"visual", "preview"}:
        scene_clip = render_scene(project, name, "l", work, target == "preview")
        if target == "visual":
            at = min(4, video.duration(scene_clip) / 3)
            video.run(
                [
                    "ffmpeg",
                    "-y",
                    "-loglevel",
                    "error",
                    "-ss",
                    str(at),
                    "-i",
                    str(scene_clip),
                    "-frames:v",
                    "1",
                    "-q:v",
                    "3",
                    str(work / "poster.jpg"),
                ]
            )
        return
    if target in {"mix", "transition"}:
        listen(project, name, work, target == "transition")
        return
    plan = manifest(project)
    settings = plan["settings"]
    quality = "l" if target == "draft" else settings["quality"]
    intro = work / "intro.mp4"
    channel, _, channel_bed = video.build_splash(quality, intro)
    channel_cfg = video.Config(rel="studio", music_db=0, lead=0, tail=0, pace={}, sync={})
    clips = []
    for index, ident in enumerate(plan["scenes"], 1):
        folder = work / f"{index:02d}-{ident}"
        if target == "draft":
            state = scene_versions(project, ident, settings)
            cached = music.preview_source(project, ident)
            if ident in ready and cached.is_file():
                clips.append(cached)
            elif use_cards:
                clips.append(placeholder(state["document"]["title"], music.planned_length(project, ident), folder))
            else:
                raise ValueError(f"{state['document']['title']} still needs a preview.")
        else:
            clips.append(render_scene(project, ident, quality, folder, True))
    lengths = [video.duration(clip) for clip in clips]
    mixer = music.Mixer(project, work, channel, channel_bed, music.effective(project, plan))
    mixed = [mixer.render(i, clips, lengths)[0] for i in range(len(clips))]
    video.join_and_mix(channel_cfg, channel, [intro, *mixed], work, work / "video.mp4", None, 0)


def listen(project: Path, name: str, work: Path, transition: bool) -> None:
    """Create a listening sample using the same scene mixer as export."""
    plan = manifest(project)
    index = plan["scenes"].index(name)
    clips = [music.preview_source(project, ident) for ident in plan["scenes"]]
    lengths = [
        video.duration(clip) if clip.is_file() else music.planned_length(project, ident)
        for ident, clip in zip(plan["scenes"], clips, strict=True)
    ]
    mixes = music.effective(project, plan)
    channel = video.load_channel()
    first = index - int(transition)
    bed = (
        video.build_splash("l", work / "intro.mp4")[2]
        if any(music.audible_track(mix) == "channel" for mix in mixes[first : index + 1])
        else channel.track
    )
    mixer = music.Mixer(project, work, channel, bed, mixes)
    current, chart = mixer.render(index, clips, lengths, plot=True)
    command = ["ffmpeg", "-y", "-loglevel", "error"]
    if transition:
        previous, _ = mixer.render(first, clips, lengths)
        chart["offset"] = min(4, lengths[first])
        command += [
            "-ss",
            str(lengths[first] - chart["offset"]),
            "-i",
            str(previous),
            "-i",
            str(current),
            "-filter_complex",
            "[0:a]asetpts=PTS-STARTPTS[tail];[1:a]asetpts=PTS-STARTPTS[scene];[tail][scene]concat=n=2:v=0:a=1[a]",
            "-map",
            "[a]",
        ]
    else:
        command += ["-i", str(current), "-map", "0:a"]
    video.run([*command, "-c:a", "aac", "-b:a", "192k", str(work / "mix.m4a")])
    save_json(work / "mix.json", chart)


if __name__ == "__main__":
    specification: dict[str, Any] = json.loads(Path(sys.argv[1]).read_text())
    produce(
        Path(specification["project"]),
        specification["action"],
        specification["scene"],
        Path(specification["work"]),
        specification["ready"],
        specification["placeholders"],
    )
