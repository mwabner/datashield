import json
import pytest
from fastapi.testclient import TestClient
from datashield import api

CSV = ("customer_id;name;email;age;revenue\n" + "\n".join(
    f"{i};Test Person {i};demo{i}@example.invalid;{50+i%5};{100+i}" for i in range(1, 11))).encode()

@pytest.fixture
def client():
    api.SESSIONS.clear()
    c = TestClient(api.app, base_url="http://127.0.0.1:8000")
    c.headers["X-DataShield-Session"] = c.post("/api/session").json()["session"]
    return c

def load(c, data=CSV):
    return c.post("/api/data", files={"file": ("k.csv", data)}, data={"format": "csv"})

def config(data, **over):
    base = dict(fields=data["fields"], mode="analytics", domain="demo", k=5, qi=data["qi"],
                output="csv", delimiter=";", filename="export")
    base.update(over)
    return base

def approved(c):
    d = load(c).json()
    cfg = config(d)
    rev = c.put("/api/config", json=cfg).json()["revision"]
    assert c.post("/api/approve", json={"revision": rev, "purpose": "Interner Test", "confirmed": True}).status_code == 200
    return d, cfg, rev

def export(c, rev, purpose="Interner Test"):
    return c.post("/api/export", json={"revision": rev, "purpose": purpose})

def test_exercise_matches_0_3(client):
    d, cfg, rev = approved(client)
    res = export(client, rev)
    lines = res.content.decode("utf-8-sig").splitlines()
    assert lines[0] == "customer_id;age;revenue" and len(lines) == 11
    report = client.put("/api/config", json=cfg).json()["report"]
    assert report["min_group"] == 10 and report["utility"]["revenue"]["sum_after"] == 1055
    blocked = client.put("/api/config", json=config(d, k=20)).json()
    assert blocked["report"]["field_blocks"]["age"] == ["Mindestgruppengröße unterschritten"]
    assert client.post("/api/approve", json={"revision": blocked["revision"], "purpose": "x", "confirmed": True}).status_code == 409
    assert export(client, blocked["revision"]).status_code == 409

# Regel: jede Änderung hebt die Freigabe auf, auch wenn man sie zurücknimmt.
def test_data_change_invalidates(client):
    d, cfg, rev = approved(client)
    load(client)
    assert export(client, rev).status_code == 409
    new = client.put("/api/config", json=cfg).json()["revision"]
    assert export(client, new).status_code == 409

@pytest.mark.parametrize("over", [{"k": 6}, {"domain": "x"}, {"filename": "y"}, {"output": "json"}, {"delimiter": ","}])
def test_config_change_invalidates(client, over):
    d, cfg, rev = approved(client)
    client.put("/api/config", json={**cfg, **over})
    new = client.put("/api/config", json=cfg).json()["revision"]
    assert export(client, rev).status_code == 409
    assert export(client, new).status_code == 409

def test_field_rule_change_invalidates(client):
    d, cfg, rev = approved(client)
    fields = [dict(f, width=5) for f in cfg["fields"]]
    new = client.put("/api/config", json={**cfg, "fields": fields}).json()["revision"]
    assert export(client, new).status_code == 409

def test_rejected_config_invalidates(client):
    d, cfg, rev = approved(client)
    bad = [dict(f, target="same") for f in cfg["fields"]]
    assert client.put("/api/config", json={**cfg, "fields": bad}).status_code == 422
    assert export(client, rev).status_code == 409

def test_key_change_invalidates(client):
    d, cfg, rev = approved(client)
    next(iter(api.SESSIONS.values()))["key"] = b"z" * 32
    assert export(client, rev).status_code == 409

def test_purpose_change_invalidates(client):
    d, cfg, rev = approved(client)
    assert export(client, rev, "Weitergabe").status_code == 409
    client.delete("/api/approve")
    assert export(client, rev).status_code == 409

def test_preview_hides_values_by_default(client):
    d = load(client).json()
    client.put("/api/config", json=config(d))
    hidden = client.post("/api/preview", json={"reveal": False})
    assert "Test Person" not in hidden.text and "demo1@" not in hidden.text and "101" not in hidden.text
    shown = client.post("/api/preview", json={"reveal": True}).json()
    age = [c["source"] for c in shown["columns"]].index("age")
    assert shown["rows"][0][age] == {"before": "51", "after": "50–59", "changed": True}

def test_local_only(client):
    assert client.post("/api/session", headers={"Host": "evil.example"}).status_code == 403
    assert client.post("/api/session", headers={"Origin": "http://evil.example"}).status_code == 403
    assert client.get("/api/report", headers={"X-DataShield-Session": "nope"}).status_code == 401

def test_limits_and_no_raw_values_in_errors(client):
    assert load(client, b"a\n" + b"x" * (21 * 1024 * 1024)).status_code == 413
    bad = load(client, b"geheim;geheim\n1;2")
    assert bad.status_code == 400 and "geheim" not in bad.text
    invalid = client.put("/api/config", json={"domain": "geheim"})
    assert invalid.status_code == 422 and "geheim" not in invalid.text

def test_sessions_are_isolated(client):
    d, cfg, rev = approved(client)
    other = client.post("/api/session").json()["session"]
    assert client.post("/api/export", headers={"X-DataShield-Session": other},
                       json={"revision": rev, "purpose": "Interner Test"}).status_code == 409

def test_report_and_demo(client):
    d = client.post("/api/data", data={"demo": "true"}).json()
    assert d["rows"] == 10
    client.put("/api/config", json=config(d))
    report = json.loads(client.get("/api/report").text)
    assert report["Status"] == "Gesperrt" and report["Kleinste Gruppe"] == 10

def test_export_failure_keeps_values_out_of_the_error(client):
    d = load(client, b"label\nGEHEIM\x01\nGEHEIM\x01\nGEHEIM\x01\n").json()
    fields = [dict(d["fields"][0], include=True, action="keep")]
    client.put("/api/config", json=config(d, fields=fields, output="xlsx"))
    s = next(iter(api.SESSIONS.values()))
    rev = s["revision"]
    s["result"]["info"]["label"]["class"] = "numeric"  # nur um die Freigabe zu erreichen
    assert client.post("/api/approve", json={"revision": rev, "purpose": "t", "confirmed": True}).status_code == 200
    res = export(client, rev, "t")
    assert res.status_code == 422 and "GEHEIM" not in res.text

def test_session_in_use_is_not_evicted(client):
    load(client)
    for _ in range(3):
        client.post("/api/session")
    client.post("/api/profile", json={"mode": "ki"})
    client.post("/api/session")
    assert client.post("/api/profile", json={"mode": "ki"}).status_code == 200

def test_every_accepted_config_gets_its_own_revision(client):
    d = load(client).json()
    s = next(iter(api.SESSIONS.values()))
    body = api.Config(**config(d))
    assert api.set_config(body, None, s)["revision"] != api.set_config(body, None, s)["revision"]

def test_infinite_numbers_do_not_break_the_check(client):
    d = load(client, b"wert\ninf\n2\n").json()
    res = client.put("/api/config", json=config(d))
    assert res.status_code == 200 and res.json()["report"]["utility"] == {}
