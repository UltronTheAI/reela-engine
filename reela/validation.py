from pathlib import Path
def check_runtime(root):
    root=Path(root); return {'voice':(root/'assets/voice/voice.mp3').exists(),'voice_json':(root/'assets/voice/voice.json').exists()}
