#!/usr/bin/env python3
"""Check the published home-scale week against tools/curated-body.json.

No network. Fails if a measurement date, value, or the InBody/activity
series drifts, or if extract.py would drop the curated rows.
"""
import json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
cur = json.loads((ROOT / "tools" / "curated-body.json").read_text(encoding="utf-8"))

assert data["bia"][:4] == cur["bia"]
assert data["reported"] == cur["reported"]
assert [r["d"] for r in data["bia"]] == ["2026-11-20", "2026-11-21", "2026-11-22", "2026-11-23",
                                         "2026-11-27", "2026-11-29", "2026-12-01",
                                         "2026-12-03", "2026-12-07", "2026-12-09", "2026-12-12", "2026-12-19"]
assert [(r["kg"], r["pbf"], r["ffm"]) for r in data["bia"]] == [
    (76.25, 25.6, 56.7), (75.8, 25.6, 56.4), (76.5, 26.0, 56.6), (76.4, 25.1, 57.2),
    (75.75, 25.0, 56.8), (75.8, 25.1, 56.8), (75.8, 25.3, 56.6),
    (76.0, 25.4, 56.7), (76.05, 25.6, 56.6), (75.4, 25.4, 56.2), (75.95, 25.5, 56.6), (75.95, 24.1, 57.6)]
assert [r["t"] for r in data["bia"][4:]] == [
    "09:20:02", "09:18:38", "07:33:18", "07:42:29", "07:26:20", "07:44:51", "09:19:52", "09:48:07"]
assert data["bia"][0]["tod"] == "morning" and "t" not in data["bia"][0]
assert data["bia"][1]["pick"] == "last-of-two-same-weight"
assert data["bia"][3]["t"] == "08:54:37" and data["bia"][3]["bmi"] == 26.4
for r in data["bia"]:
    assert r["tz"] == "Asia/Bangkok" and r["src"] == "zepp-amazfit" and r["method"] == "home-bia"
    assert "smm" not in r and abs(r["kg"] * (1 - r["pbf"] / 100) - r["ffm"]) < 0.06

base, waist, waist2 = data["reported"]
assert waist2 == {"d": "2026-12-08", "tod": "morning", "tz": "Asia/Bangkok", "cm": 93.98, "inches": 37,
                  "src": "manual", "kind": "waist", "meal": "fasted"}
assert base["d"] == "2026-11-16" and base["tod"] == "morning" and base["kind"] == "baseline"
assert base["kg"] == 77.0 and base["inches"] == 38 and base["cm"] == 96.52
assert waist["d"] == "2026-11-23" and waist["t"] == "09:12" and waist["kind"] == "waist"
assert waist["inches"] == 37.5 and waist["cm"] == 95.25 and waist["meal"] == "fasted"
assert "kg" not in waist
for r in data["reported"]:
    assert r["tz"] == "Asia/Bangkok" and r["src"] == "manual"
    assert round(r["inches"] * 2.54, 2) == r["cm"]

ib = data["inbody"]
assert ib == [{"date": "2026-11-15 16:08", "kg": 77.7, "smm": 28.5, "fatKg": 26.5, "pbf": 34.1,
               "visceral": 12, "whr": 0.94, "bmr": 1476, "ffm": 51.2, "score": 60, "bmi": 26.9}]
assert data["start"] == "2026-11-01"
# Synced scale: weight-only evening readings (25 Nov, 16 Dec) stay in bodyMass
assert data["bodyMass"] == [["2026-11-25", 76.95, "app"], ["2026-12-16", 76.0, "app"]]
assert data["waist"] == [] and data["bodyFatPct"] == [["2026-12-19", 24.1]] and data["manual"] == []
assert data["exportLastFullDay"] == "2026-12-28"
assert data["daily"][0] == ["2026-11-01", 411, 5366, 3]
assert data["daily"][15] == ["2026-11-16", 764, 7416, 79]
assert data["daily"][21] == ["2026-11-22", 970, 15473, 77]
assert data["daily"][35] == ["2026-12-06", 953, 9873, 91]
assert data["daily"][-1] == ["2026-12-29", 12, 2, 0]
assert len(data["daily"]) == 59 and len(data["workouts"]) == 52 and len(data["rhr"]) == 56
assert data["workouts"][0]["d"] == "2026-11-02" and data["workouts"][-1]["d"] == "2026-12-25"
assert data["rhr"][0][0] == "2026-11-01" and data["rhr"][-1][0] == "2026-12-28"
assert data["generated"] >= "2026-12-30 07:28"
raw = (ROOT / "data.json").read_text(encoding="utf-8")
early = sorted({d for d in re.findall(r"20\d\d-\d\d-\d\d", raw) if d < "2026-11-01"})
assert early == [], early

html = (ROOT / "index.html").read_text(encoding="utf-8")
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
assert 'var VER="v1.7"' in html and "k-fit-v1.7" in sw
assert 'bits.push("นัดเช็กเอว' not in html
assert 'D.start||"2026-11-01"' in html
assert html.count('==="fasted"?" · ก่อนกินอาหาร"') == 2
assert "D.bia" in html and "publishedKg" in html and "z:5" in html
assert "กล้ามเนื้อโครงร่าง (SMM)" in html and "มวลไร้ไขมัน" in html
script = html.split("<script>", 1)[1].split("</script>", 1)[0]
subprocess.run(["node", "--check", "-"], input=script, text=True, encoding="utf-8", check=True)

src = (ROOT / "tools" / "extract.py").read_text(encoding="utf-8")
ns = {"__file__": str(ROOT / "tools" / "extract.py")}
exec(src.split("XML = sys.argv[1]", 1)[0], ns)
assert ns["load_curated"]() == (cur["bia"], cur["reported"])
sample = {
    "daily": [["2026-10-31", 1, 1, 1], ["2026-11-01", 2, 2, 2]],
    "bodyMass": [["2026-10-24", 76.0, "watch"]],
    "waist": [["2026-10-01", 90]],
    "bodyFatPct": [],
    "rhr": [["2026-10-31", 50], ["2026-11-02", 52]],
    "workouts": [{"d": "2026-10-16"}, {"d": "2026-11-02"}],
    "manual": [{"d": "2018-04-22"}],
    "bia": [{"d": "2026-11-20", "kg": 1}],
    "reported": [{"d": "2026-11-16"}],
    "inbody": [{"date": "2020-01-01 00:00"}, {"date": "2026-11-15 16:08"}],
}
ns["clip_published"](sample)
assert sample["start"] == "2026-11-01"
assert sample["daily"] == [["2026-11-01", 2, 2, 2]]
assert sample["bodyMass"] == [] and sample["waist"] == [] and sample["manual"] == []
assert sample["rhr"] == [["2026-11-02", 52]]
assert [r["d"] for r in sample["workouts"]] == ["2026-11-02"]
assert sample["bia"][0]["d"] == "2026-11-20" and sample["reported"][0]["d"] == "2026-11-16"
assert [r["date"] for r in sample["inbody"]] == ["2026-11-15 16:08"]
mb = []
merged = ns["merge_scale"]({
    "2026-11-20 06:39:01 +0700": {"kg": 76.25},                       # curated date: ignored
    "2026-11-27 09:20:02 +0700": {"kg": 75.75, "pbf": 25.0, "ffm": 56.8},
    "2026-11-27 18:00:00 +0700": {"kg": 76.1, "pbf": 25.2, "ffm": 56.9},  # second of day: ignored
    "2026-11-25 17:59:24 +0700": {"kg": 76.95},                       # weight only -> bodyMass
}, cur["bia"], cur["reported"], mb)
assert [r["d"] for r in merged] == ["2026-11-20", "2026-11-21", "2026-11-22", "2026-11-23", "2026-11-27"]
assert merged[-1]["t"] == "09:20:02" and merged[-1]["kg"] == 75.75
assert mb == [["2026-11-25", 76.95, "app"]]
print("check_body ok", data["generated"])
