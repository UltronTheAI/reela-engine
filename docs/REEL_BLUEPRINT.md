# Declarative blueprint workflow

Planning reads `assets/voice/voice.json`, resolves captions/styles/assets/timing with a seed, and atomically writes `reel.json`. `python main.py --render-only --reel reel.json` loads that file and renders only its declared decisions. Existing blueprints are copied to `output/blueprint-history/` before replacement.

