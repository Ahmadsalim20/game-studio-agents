"""save_file, read_file and list_files must stay inside game_output."""


def test_save_then_read_round_trip(tools):
    saved = tools.save_file("design_doc.md", "# لعبة\nمحتوى")
    assert saved["status"] == "success"
    assert tools.read_file("design_doc.md") == {"status": "success", "content": "# لعبة\nمحتوى"}


def test_save_creates_subfolders(tools):
    assert tools.save_file("levels/level1.json", "{}")["status"] == "success"
    assert (tools.OUTPUT_DIR / "levels" / "level1.json").read_text(encoding="utf-8") == "{}"


def test_save_overwrites_existing_file(tools):
    tools.save_file("game.py", "v1")
    tools.save_file("game.py", "v2")
    assert tools.read_file("game.py")["content"] == "v2"


def test_save_refuses_path_traversal(tools, tmp_path):
    result = tools.save_file("../escape.txt", "x")
    assert result["status"] == "error"
    assert not (tmp_path / "escape.txt").exists()


def test_save_refuses_absolute_path(tools, tmp_path):
    outside = tmp_path / "outside.txt"
    assert tools.save_file(str(outside), "x")["status"] == "error"
    assert not outside.exists()


def test_save_refuses_the_output_folder_itself(tools):
    assert tools.save_file("", "x")["status"] == "error"
    assert tools.save_file(".", "x")["status"] == "error"


def test_read_missing_file(tools):
    assert tools.read_file("nothing.md")["status"] == "error"


def test_read_refuses_path_traversal(tools, tmp_path):
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    result = tools.read_file("../secret.txt")
    assert result["status"] == "error"
    assert "content" not in result


def test_read_refuses_a_folder(tools):
    tools.save_file("levels/level1.json", "{}")
    assert tools.read_file("levels")["status"] == "error"


def test_list_files_when_folder_does_not_exist(tools):
    assert not tools.OUTPUT_DIR.exists()
    assert tools.list_files() == {"status": "success", "files": []}


def test_list_files_is_sorted_and_relative(tools):
    tools.save_file("b.md", "")
    tools.save_file("levels/a.json", "")
    tools.save_file("a.md", "")
    files = tools.list_files()["files"]
    assert files == sorted(files)
    assert set(files) == {"a.md", "b.md", str(tools.Path("levels") / "a.json")}
