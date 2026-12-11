from engine.core.project import ProjectStore


def test_create_and_list_projects(tmp_path):
    store = ProjectStore(tmp_path / "p.db")
    project = store.create_project("demo", "clip.mp4")
    assert project.id == 1
    assert store.list_projects()[0].name == "demo"
    assert store.get_project(1).media_path == "clip.mp4"


def test_add_and_list_edits(tmp_path):
    store = ProjectStore(tmp_path / "p.db")
    project = store.create_project("demo", "clip.mp4")
    store.add_edit(project.id, "captions", {"segments": 3})
    edits = store.list_edits(project.id)
    assert len(edits) == 1
    assert edits[0].kind == "captions"
    assert edits[0].payload == {"segments": 3}


def test_get_missing_project(tmp_path):
    store = ProjectStore(tmp_path / "p.db")
    assert store.get_project(999) is None


def test_store_persists_across_instances(tmp_path):
    db = tmp_path / "p.db"
    ProjectStore(db).create_project("kept", "a.mp4")
    assert ProjectStore(db).list_projects()[0].name == "kept"
