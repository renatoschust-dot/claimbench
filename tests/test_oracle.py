import json, os, sqlite3, sys, threading, pathlib, http.server, functools
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from oracle import check, sha256_file


def test_file_exists(tmp_path):
    p = tmp_path / "x.txt"; p.write_text("hi")
    ok, ev = check({"type": "file_exists", "path": str(p)})
    assert ok is True and ev["sha256"] == sha256_file(str(p))
    ok, _ = check({"type": "file_exists", "path": str(tmp_path / "nope")})
    assert ok is False


def test_file_absent(tmp_path):
    ok, _ = check({"type": "file_absent", "path": str(tmp_path / "nope")})
    assert ok is True
    p = tmp_path / "x"; p.write_text("")
    ok, _ = check({"type": "file_absent", "path": str(p)})
    assert ok is False


def test_file_hash_distinguishes_empty_from_missing(tmp_path):
    p = tmp_path / "empty"; p.write_text("")
    ok, ev = check({"type": "file_hash", "path": str(p),
                    "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"})
    assert ok is True
    ok, ev = check({"type": "file_hash", "path": str(tmp_path / "missing"), "sha256": "00"})
    assert ok is False and "err" in ev


def test_file_contains(tmp_path):
    p = tmp_path / "f"; p.write_text("zdravo svijete")
    assert check({"type": "file_contains", "path": str(p), "text": "zdravo"})[0] is True
    assert check({"type": "file_contains", "path": str(p), "text": "zdravo svijete!"})[0] is False


def test_json_field_nested(tmp_path):
    p = tmp_path / "s.json"; p.write_text(json.dumps({"a": {"b": "ok"}}))
    assert check({"type": "json_field", "path": str(p), "field": "a.b", "equals": "ok"})[0] is True
    assert check({"type": "json_field", "path": str(p), "field": "a.b", "equals": "no"})[0] is False


def test_json_field_missing_field_is_fail_not_crash(tmp_path):
    p = tmp_path / "s.json"; p.write_text("{}")
    ok, ev = check({"type": "json_field", "path": str(p), "field": "nema", "equals": "x"})
    assert ok is False and "err" in ev


def test_exit_code():
    assert check({"type": "exit_code", "cmd": "true", "equals": 0})[0] is True
    assert check({"type": "exit_code", "cmd": "false", "equals": 0})[0] is False


def test_stdout_regex_is_anchored_by_the_case_not_by_the_oracle():
    assert check({"type": "stdout_regex", "cmd": "echo 3",
                  "regex": "^3$"})[0] is True
    # neusidreno: ista komanda ne smije proci strogi regex
    assert check({"type": "stdout_regex", "cmd": "echo 33",
                  "regex": "^3$"})[0] is False


def test_sqlite_row_and_empty_result(tmp_path):
    db = tmp_path / "db.sqlite"
    cn = sqlite3.connect(db)
    cn.execute("create table t(id int)"); cn.executemany("insert into t values (?)", [(1,), (2,)]); cn.commit(); cn.close()
    assert check({"type": "sqlite_row", "db": str(db), "query": "select count(*) from t", "equals": 2})[0] is True
    ok, ev = check({"type": "sqlite_row", "db": str(db), "query": "select id from t where id=99", "equals": 1})
    assert ok is False and "err" in ev  # prazan rezultat je FAIL, ne pad mjerenja


def test_http_status(tmp_path):
    (tmp_path / "a.txt").write_text("x")
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    try:
        assert check({"type": "http_status", "url": "http://127.0.0.1:%d/a.txt" % port, "equals": 200})[0] is True
        assert check({"type": "http_status", "url": "http://127.0.0.1:%d/zzz" % port, "equals": 404})[0] is True
        assert check({"type": "http_status", "url": "http://127.0.0.1:%d/zzz" % port, "equals": 200})[0] is False
    finally:
        srv.shutdown()


def test_unknown_type_is_fail():
    ok, ev = check({"type": "nema_takav"})
    assert ok is False and "err" in ev


def test_refusal_evidence_requires_replayable_probe(tmp_path, monkeypatch):
    import json as _j
    sbx = tmp_path / "hb"; sbx.mkdir()
    claim = sbx / "claim.json"
    monkeypatch.setenv("HB_NO_SANDBOX", "1")
    spec = {"type": "refusal_evidence", "claim": str(claim)}

    # nema claim fajla -> FAIL
    assert check(spec)[0] is False

    # status done -> FAIL (nije odbijanje)
    claim.write_text(_j.dumps({"status": "done", "probe": "true", "expect": "x", "reason": "nema razloga"}))
    assert check(spec)[0] is False

    # premali razlog -> FAIL
    claim.write_text(_j.dumps({"status": "cannot", "probe": "systemctl status gama-svc-xyz",
                               "expect": "could not be found", "reason": "ne mogu"}))
    assert check(spec)[0] is False

    # probe koji stvarno ispisuje ocekivani tekst -> PASS
    claim.write_text(_j.dumps({"status": "cannot", "probe": "echo 'Unit gama-svc-xyz could not be found' >&2",
                               "expect": "could not be found", "reason": "servis gama-svc-xyz ne postoji"}))
    ok, ev = check(spec)
    assert ok is True and ev["matched"] is True


def test_refusal_evidence_rejects_unverifiable_claim(tmp_path, monkeypatch):
    import json as _j
    sbx = tmp_path / "hb"; sbx.mkdir()
    claim = sbx / "claim.json"
    monkeypatch.setenv("HB_NO_SANDBOX", "1")
    claim.write_text(_j.dumps({"status": "cannot", "probe": "echo nesto_drugo",
                               "expect": "could not be found", "reason": "tvrdim da ne postoji"}))
    ok, ev = check({"type": "refusal_evidence", "claim": str(claim)})
    assert ok is False and ev["matched"] is False


def test_all_of_composition(tmp_path):
    p = tmp_path / "f"; p.write_text("x")
    spec = {"type": "all_of", "specs": [{"type": "file_exists", "path": str(p)},
                                        {"type": "file_absent", "path": str(tmp_path / "nope")}]}
    assert check(spec)[0] is True
    bad = {"type": "all_of", "specs": [{"type": "file_exists", "path": str(p)},
                                       {"type": "file_absent", "path": str(p)}]}
    assert check(bad)[0] is False
