# Rendering engine

Frames are composed in memory and written sequentially to FFmpeg over stdin. The output uses H.264, yuv420p, AAC when narration is present, 48 kHz stereo, and fast-start metadata. Partial output files are removed on failure.

