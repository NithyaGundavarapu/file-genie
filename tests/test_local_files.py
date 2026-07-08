from modules import local_files


class FakeUploadedFile:
    def __init__(self, name: str, data: bytes, mime_type: str = "text/plain"):
        self.name = name
        self.type = mime_type
        self.size = len(data)
        self._data = data

    def getvalue(self) -> bytes:
        return self._data


def test_store_and_list_uploads():
    session_state: dict = {}
    f = FakeUploadedFile("notes.txt", b"hello world")

    local_files.store_uploads([f], session_state)
    listed = local_files.list_local_files(session_state)

    assert len(listed) == 1
    assert listed[0]["name"] == "notes.txt"
    assert listed[0]["size"] == len(b"hello world")


def test_store_uploads_skips_duplicate_names():
    session_state: dict = {}
    f1 = FakeUploadedFile("notes.txt", b"version one")
    f2 = FakeUploadedFile("notes.txt", b"version two")

    local_files.store_uploads([f1], session_state)
    local_files.store_uploads([f2], session_state)

    assert len(local_files.list_local_files(session_state)) == 1


def test_get_local_file_returns_full_record():
    session_state: dict = {}
    f = FakeUploadedFile("report.txt", b"content")
    local_files.store_uploads([f], session_state)

    doc_id = local_files.list_local_files(session_state)[0]["id"]
    doc = local_files.get_local_file(session_state, doc_id)

    assert doc["data"] == b"content"
    assert doc["source"] == "local"


def test_get_local_file_missing_id_returns_none():
    assert local_files.get_local_file({}, "nonexistent") is None
