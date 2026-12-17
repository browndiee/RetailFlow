from src.utils import journal


def test_append_searchable_log(monkeypatch, tmp_path):
    monkeypatch.setattr(journal, "LOG_DIR", tmp_path)
    journal.record("prompt", "Tạo báo cáo", "token=abc </script>\nXem bảng")
    first = (tmp_path / "activity.jsonl").read_bytes()
    journal.observed("validate", lambda: {"run_id": "x1"})
    assert (tmp_path / "activity.jsonl").read_bytes().startswith(first)
    assert len((tmp_path / "activity.jsonl").read_text(encoding="utf8").splitlines()) == 3
    view = (tmp_path / "index.html").read_text(encoding="utf8")
    assert "abc" not in view and "Tạo báo cáo" in view and "x1" in view
    assert view.count("</script>") == 1
