# -*- coding: utf-8 -*-
"""A build install wipes userdata; the helper's local-only data must survive it."""
import os

import pytest

from resources.libs import wizard


@pytest.fixture()
def userdata(tmp_path, monkeypatch):
    monkeypatch.setattr(wizard.CONFIG, "USERDATA", str(tmp_path), raising=False)
    folder = tmp_path / "addon_data" / wizard.LOCAL_DATA_ADDON
    folder.mkdir(parents=True)
    return folder


def test_saves_and_restores_local_files(userdata):
    (userdata / "favorites.json").write_bytes(b'{"pinned": {"1": 2}}')
    (userdata / "progress.json").write_bytes(b'{"1": {"progress": 5}}')
    (userdata / "season_map.json").write_bytes(b"cache, not kept")
    saved = wizard.save_local_data()
    assert set(saved) == {"favorites.json", "progress.json"}
    for child in userdata.iterdir():          # the wipe
        child.unlink()
    assert wizard.restore_local_data(saved) == 2
    assert (userdata / "favorites.json").read_bytes() == b'{"pinned": {"1": 2}}'
    assert (userdata / "progress.json").read_bytes() == b'{"1": {"progress": 5}}'
    assert not (userdata / "season_map.json").exists()


def test_nothing_to_save_is_a_noop(userdata):
    assert wizard.save_local_data() == {}
    assert wizard.restore_local_data({}) == 0


def test_restore_recreates_missing_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(wizard.CONFIG, "USERDATA", str(tmp_path), raising=False)
    assert wizard.restore_local_data({"hidden.json": b"{}"}) == 1
    assert os.path.exists(tmp_path / "addon_data" / wizard.LOCAL_DATA_ADDON / "hidden.json")


def test_empty_files_are_not_carried(userdata):
    (userdata / "resume.json").write_bytes(b"")
    assert wizard.save_local_data() == {}
