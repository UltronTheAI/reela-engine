# Audio engine

<p><img src="../assets/memes/awkward-reaction.png" alt="Reaction: Narration stays the star; SFX are the little ?yep? in the background." width="104"> <img src="../assets/stickers/microphone.png" alt="Related scrapbook sticker" width="64"></p>

> **Meme translation:** Narration stays the star; SFX are the little ?yep? in the background.

Narration starts at timeline zero. The renderer reads scene `sound_effects` events from `reel.json`, resolves each event's asset and frame timestamp, then builds FFmpeg filters for gain, trims, fades and delay. Voice, music and effects are mixed and limited in FFmpeg; all tracks are trimmed to the blueprint duration.

Default blueprint levels are voice 1.0, music 0.12 and SFX master 0.30. `--no-music` and `--no-sfx` suppress optional tracks. Missing optional effects produce a warning; they are never synthesized. The SFX master gain is applied once, so a per-event gain is relative to that master.

If sound lands on the wrong visual, inspect the event's `start_frame` and the associated animation event in `reel.json`. Do not ?fix? it by shifting narration. That is how one tiny sync bug becomes a whole-reel time-travel incident.
