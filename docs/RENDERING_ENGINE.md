# Rendering engine

<p><img src="../assets/memes/cat-laptop.png" alt="Reaction: Frames stream to FFmpeg; the RAM does not need to adopt 130,000 roommates." width="104"> <img src="../assets/stickers/desktop-computer.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** Frames stream to FFmpeg; the RAM does not need to adopt 130,000 roommates.

Frames are composed in memory and written sequentially to FFmpeg over stdin. The output uses H.264, yuv420p, AAC when narration is present, 48 kHz stereo, and fast-start metadata. Partial output files are removed on failure.

Before automatic NVENC selection, the engine runs a one-frame `h264_nvenc` smoke test. This catches driver/API mismatches that encoder listing cannot detect. If that test or a live render fails, the failed process and partial output are cleaned up and rendering restarts from frame zero with libx264. Explicit `--encoder nvenc` fails with the captured diagnostic instead of silently falling back.

The video duration comes from FFprobe's narration duration. `total_frames = ceil(duration * fps)`, and `-t` bounds the encoded media to the blueprint duration. Music loops only as needed and all mixed audio is trimmed with the final output.

`render_blueprint()` consumes scenes directly. Character, sticker and meme objects are positioned from their blueprint coordinates, transformed with local entrance/idle timelines, and composited in z-order. Captions use serialized word intervals and typography styles; they are laid out before reveal so already-visible words remain stable. Scene transitions blend outgoing and incoming scene frames at boundaries.

