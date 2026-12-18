# resources/

Everything for a video that is not code and cannot be generated: scripts (words and animation cues), settings, your voice
recordings and music. Audio files are stored with Git LFS (`.gitattributes`). Text files are plain git. Nothing generated is here.

The folders mirror the code. A video whose scenes are in `scenes/<path>/` has its files in `resources/video/<path>/`.

```
resources/video/
    README.md                                 the video workflow
    channel/channel.toml                      which music track, and how the splash and the music are cut from it
    channel/music/                            the track, shared by every video (+ LICENSES.md)
    <series>/README.md                        the look and the rules of a series
    <series>/<NN-topic>/script.md             what you say, cut into blocks, each with its animation cues (`@manim`)
    <series>/<NN-topic>/video.toml            build settings
    <series>/<NN-topic>/voice/<scene>.wav     your voice, one file per scene
```

- `<scene>` is the scene name, the file name without the `s`: `s02_one_hot.py` is `02_one_hot`. A scene with no voice
  file plays silent, so you can add the voice scene by scene.
- Formats: `.wav`, `.flac`, `.mp3` or `.m4a`. Keep one file per scene.
- **The `.wav` voice files that I made are placeholders** read by the macOS `say` voice from the spoken text of `script.md`.
  Record over them with the same file names.
- Music: one track for the whole channel (`resources/video/channel/channel.toml` says which). The build cuts the
  splash sound and the looping bed from it, into `build/`. Only the original track is committed. Write the source and licence of each track in `LICENSES.md` before you commit it.
