import pytest
from explorer_preview import preview_rendering as render


def test_slots_and_budget():
    from explorer_preview.resources import lease, budget, limits
    from uuid import uuid4
    name = 'Local\\' + uuid4().hex
    with lease(name, slots=1):
        with pytest.raises(TimeoutError):
            with lease(name, slots=1):
                pytest.fail('Double admission')
    with lease(name, slots=1):
        pass
    assert limits()['windows'] >= 1
    assert not budget(128, 10, 100, 0)
    assert not budget(16, 8, 4, 2)
    assert budget(16, 8, 6, 2)


def test_dimensions_volume_and_open(cube, monkeypatch):
    from explorer_preview.viewer_app import diagnose, shell
    model = render.prepare_arrays(cube.positions, cube.faces)
    monkeypatch.setattr(shell, 'FRENCH', False)
    assert 'Volume: 8.00 cm³' in diagnose(model)
    monkeypatch.setattr(shell, 'FRENCH', True)
    text = diagnose(model)
    assert '8,00 cm³' in text and 'PLA 9,92 g' in text
    model.faces = model.faces[:-1]
    assert 'Étanche : non' in diagnose(model) and 'cm³' not in diagnose(model)


def test_files(tmp_path):
    from explorer_preview.viewer_app import neighbor, remember, recent
    paths = [tmp_path / name for name in ('a.STL', 'b.stp', 'c.txt')]
    for path in paths:
        path.touch()
    assert neighbor(paths[0], -1) == paths[1]
    history = tmp_path / 'history.json'
    for path in paths[:2] + paths[:1]:
        remember(history, path)
    assert recent(history) == paths[:2]


def test_window_load(qapp, tmp_path, qtbot, monkeypatch):
    from explorer_preview import viewer_app as app
    monkeypatch.setattr(app, 'HISTORY', tmp_path / 'recent.json')
    path = tmp_path / 'modèle.obj'
    path.write_bytes(b'v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n')
    window = app.Viewer()
    qtbot.addWidget(window)
    window.show()
    with qtbot.waitSignal(window.canvas.loaded, timeout=5000):
        window.open_path(path)
    assert window.canvas.mesh is not None and path.name in window.windowTitle()
    assert not (tmp_path / 'ready').exists()
    assert app.recent(app.HISTORY) == [path]


def test_native_input_never_overwrites_sibling(tmp_path, monkeypatch):
    from explorer_preview.viewer_app import read_model
    from explorer_preview import step_preview
    source = tmp_path / 'foo.step'
    source.write_bytes(b'ISO-10303-21;')
    monkeypatch.setattr(step_preview, 'mesh_step', lambda src, out: out)
    assert read_model(source) != tmp_path / 'model.mesh'
    monkeypatch.setattr(step_preview, 'MAX_INPUT', 2)
    with pytest.raises(ValueError):
        read_model(source)


def test_reload_drops_previous_geometry(qapp, qtbot, tmp_path, monkeypatch):
    from explorer_preview import viewer_app as app
    monkeypatch.setattr(app, 'HISTORY', tmp_path / 'recent.json')
    window = app.Viewer()
    qtbot.addWidget(window)
    files = [tmp_path / 'a.obj', tmp_path / 'b.obj']
    for path in files:
        path.write_bytes(b'v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n')
    with qtbot.waitSignal(window.canvas.loaded):
        window.open_path(files[0])
    closed = []
    class OldRenderer:
        def close(self):
            closed.append(True)
    window.canvas.renderer = OldRenderer()
    with qtbot.waitSignal(window.canvas.loaded):
        window.browse(1)
    assert closed and window.path == files[1]
