from __future__ import annotations

import io
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from PIL import Image

from reela.assets import AssetStore
from reela.config import RenderConfig
from reela.renderer import Renderer, _retry_file_operation


ROOT = Path(__file__).parents[1]


class FakeProcess:
    def __init__(self, command, stderr, *, returncode=0, output=b'fake mp4'):
        self.command = command
        self.stderr = stderr
        self.returncode = None
        self.final_code = returncode
        self.output = output
        self.stdin = io.BytesIO()
        self.terminated = False
        self.waited = False

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        self.waited = True
        if self.returncode is None:
            self.returncode = self.final_code
            if self.returncode == 0:
                Path(self.command[-1]).write_bytes(self.output)
            elif self.stderr:
                self.stderr.write(b'encoder fixture failure')
                self.stderr.flush()
        return self.returncode

    def terminate(self):
        self.terminated = True
        self.returncode = -15

    def kill(self):
        self.returncode = -9


def setup_renderer(monkeypatch, tmp_path, *, returncode=0):
    import reela.renderer as renderer_module

    renderer = Renderer(RenderConfig.from_root(ROOT, preview=True), AssetStore(ROOT))
    opened_stderr = []
    processes = []

    def popen(command, **kwargs):
        opened_stderr.append(kwargs['stderr'])
        proc = FakeProcess(command, kwargs['stderr'], returncode=returncode)
        processes.append(proc)
        return proc

    monkeypatch.setattr(renderer_module, 'ffmpeg_bin', lambda name: f'{name}.exe')
    monkeypatch.setattr(renderer_module.subprocess, 'Popen', popen)
    monkeypatch.setattr(renderer, '_scene_frame', lambda *args: Image.new('RGBA', (2, 2), (20, 30, 40, 255)))
    monkeypatch.setattr(renderer_module, '_probe_render', lambda *args: {'streams': []})
    blueprint = {
        'video': {'width': 720, 'height': 1280, 'fps': 30, 'duration': 1 / 30, 'total_frames': 1},
        'audio': {}, 'scenes': [{'id': 's', 'start_frame': 0, 'end_frame': 1, 'background': {'asset': 'assets/background/minimal-white.png'}}],
    }
    return renderer, blueprint, opened_stderr, processes


def test_stderr_handles_close_before_success_cleanup(monkeypatch, tmp_path):
    renderer, bp, handles, processes = setup_renderer(monkeypatch, tmp_path)
    output = tmp_path / 'result.mp4'
    result = renderer._render_once(bp, output, None, 'libx264')
    assert result['output_bytes'] == len(b'fake mp4')
    assert output.read_bytes() == b'fake mp4'
    assert handles and all(handle.closed for handle in handles)
    assert processes[0].waited
    assert not list(tmp_path.glob('*.partial.mp4'))
    assert not list(tmp_path.glob('*.ffmpeg.stderr'))


def test_concurrent_renders_use_distinct_temporary_files(monkeypatch, tmp_path):
    renderer, bp, _, _ = setup_renderer(monkeypatch, tmp_path)
    import reela.renderer as renderer_module
    observed = []
    lock = threading.Lock()
    original = renderer_module.subprocess.Popen

    def record(command, **kwargs):
        with lock:
            observed.append((command[-1], kwargs['stderr'].name))
        return original(command, **kwargs)

    monkeypatch.setattr(renderer_module.subprocess, 'Popen', record)
    output = tmp_path / 'same-name.mp4'
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: renderer._render_once(bp, output, None, 'libx264'), range(2)))
    assert len(results) == 2
    assert output.read_bytes() == b'fake mp4'
    assert len({p for p, _ in observed}) == 2
    assert len({p for _, p in observed}) == 2


def test_failed_subprocess_preserves_old_output_and_diagnostics(monkeypatch, tmp_path):
    renderer, bp, handles, processes = setup_renderer(monkeypatch, tmp_path, returncode=1)
    output = tmp_path / 'existing.mp4'
    output.write_bytes(b'previous successful render')
    with pytest.raises(Exception, match='encoder fixture failure') as caught:
        renderer._render_once(bp, output, None, 'libx264')
    assert output.read_bytes() == b'previous successful render'
    assert handles[0].closed and processes[0].waited
    assert 'FFmpeg diagnostics:' in str(caught.value)
    log_path = Path(str(caught.value).split('FFmpeg diagnostics: ')[-1].rstrip(')'))
    assert log_path.exists()
    assert b'encoder fixture failure' in log_path.read_bytes()
    assert not list(tmp_path.glob('*.partial.mp4'))


def test_interruption_reaps_child_and_cleans_partial_but_keeps_log(monkeypatch, tmp_path):
    renderer, bp, handles, processes = setup_renderer(monkeypatch, tmp_path)
    monkeypatch.setattr(renderer, '_scene_frame', lambda *args: (_ for _ in ()).throw(KeyboardInterrupt()))
    output = tmp_path / 'interrupted.mp4'
    output.write_bytes(b'old render')
    with pytest.raises(KeyboardInterrupt):
        renderer._render_once(bp, output, None, 'libx264')
    assert processes[0].terminated and processes[0].waited
    assert handles[0].closed
    assert output.read_bytes() == b'old render'
    assert not list(tmp_path.glob('*.partial.mp4'))
    assert len(list(tmp_path.glob('*.ffmpeg.stderr'))) == 1


def test_broken_pipe_reaps_process_and_does_not_publish_partial(monkeypatch, tmp_path):
    renderer, bp, handles, processes = setup_renderer(monkeypatch, tmp_path)

    class BrokenWriter(io.BytesIO):
        def write(self, data):
            raise BrokenPipeError('encoder stopped reading')

    import reela.renderer as renderer_module
    original_popen = renderer_module.subprocess.Popen

    def broken_popen(command, **kwargs):
        proc = original_popen(command, **kwargs)
        proc.stdin = BrokenWriter()
        return proc

    monkeypatch.setattr(renderer_module.subprocess, 'Popen', broken_popen)
    output = tmp_path / 'pipe-failure.mp4'
    output.write_bytes(b'old good output')
    with pytest.raises(Exception, match='encoder stopped reading'):
        renderer._render_once(bp, output, None, 'libx264')
    assert processes[0].terminated and processes[0].waited
    assert handles[0].closed
    assert output.read_bytes() == b'old good output'
    assert not list(tmp_path.glob('*.partial.mp4'))
    assert len(list(tmp_path.glob('*.ffmpeg.stderr'))) == 1


def test_transient_windows_lock_retries_with_bounded_backoff(monkeypatch):
    attempts = []

    def operation():
        attempts.append(1)
        if len(attempts) < 3:
            exc = PermissionError('sharing violation')
            exc.winerror = 32
            raise exc
        return 'done'

    monkeypatch.setattr('reela.renderer.time.sleep', lambda delay: None)
    assert _retry_file_operation(operation, attempts=4) == 'done'
    assert len(attempts) == 3


def test_cleanup_errors_do_not_mask_original_rendering_exception(monkeypatch, tmp_path):
    renderer, bp, _, _ = setup_renderer(monkeypatch, tmp_path)
    import reela.renderer as renderer_module
    monkeypatch.setattr(renderer, '_scene_frame', lambda *args: (_ for _ in ()).throw(ValueError('original compositor error')))
    monkeypatch.setattr(renderer_module, '_stop_process', lambda *_: (_ for _ in ()).throw(OSError('stop cleanup error')))
    monkeypatch.setattr(renderer_module, '_remove_if_present', lambda *_: (_ for _ in ()).throw(OSError('file cleanup error')))
    with pytest.raises(Exception, match='original compositor error') as caught:
        renderer._render_once(bp, tmp_path/'cleanup.mp4', None, 'libx264')
    assert isinstance(caught.value.__cause__, ValueError)
    assert any('cleanup also failed' in note.lower() for note in getattr(caught.value,'__notes__',[]))


def test_render_only_cli_prints_chained_python_traceback(monkeypatch, capsys):
    import reela.cli as cli

    def fail_render(*args, **kwargs):
        try:
            raise ValueError('underlying compositor failure')
        except ValueError as cause:
            raise RuntimeError('render wrapper failure') from cause

    monkeypatch.setattr(cli.Renderer, 'render_blueprint', fail_render)
    code=cli.main(['--render-only','--encoder','cpu'])
    captured=capsys.readouterr()
    assert code == 1
    assert 'Traceback (most recent call last)' in captured.err
    assert 'underlying compositor failure' in captured.err
    assert 'render wrapper failure' in captured.err
    assert 'direct cause' in captured.err
    assert 'Render failed: Render failed:' not in captured.err


def test_debug_layout_cli_keeps_clean_default_output_separate(monkeypatch):
    import reela.cli as cli
    observed={}

    def fake_render(self, blueprint, output, voice_path=None):
        observed.update(output=str(output),debug=self.config.debug_layout)
        return {'encoder':'libx264','frames':1,'seconds':.1,'output':str(output),'output_bytes':10}

    monkeypatch.setattr(cli.Renderer,'render_blueprint',fake_render)
    monkeypatch.setattr(cli,'print_render_diagnostics',lambda *args:None)
    assert cli.main(['--render-only','--encoder','cpu','--debug-layout'])==0
    assert observed=={'output':'output/reel.debug-layout.mp4','debug':True}
