import json
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta

from icalendar import Calendar
from generate import AREAS, build, build_feeds, calendar, dates, pattern, veresti_schedule
from county import CHANGES, GLASS, LOT, STREETS, WEEK, VERESTI_URL, coverage, export_rules

NOW = datetime.fromisoformat("2026-12-15T22:15:00+00:00")


class Tests(unittest.TestCase):
    @patch.dict(CHANGES, clear=True)
    def test_veresti_app(self):
        data = veresti_schedule(NOW)
        rows = data["programs"]
        self.assertEqual(len(rows), 13)
        self.assertEqual(data["generated_at"], NOW.isoformat())
        self.assertEqual(rows["glass"]["body"], GLASS["Verești"][0])
        self.assertTrue(all(k in rows for k in ("business-rez", "business-plastic", "business-paper", "campaign")))
        for key in ("bursuceni", "hancea", "veresti", "corocaiesti"):
            for suffix, bins in (("rez", ["black"]), ("rec", ["blue", "yellow"])):
                expected = next(body for body, group in AREAS[key]["rules"] if group == bins)
                self.assertEqual(rows[f"{key}-{suffix}"]["body"], expected)
        CHANGES["hancea", ("green",)] = [dict(kind="cancel", date="2026-12-24", note="PRIVATE")]
        CHANGES["veresti", ("black",)] = [dict(kind="move", date="2026-12-23", to="2026-12-24")]
        rows = veresti_schedule(NOW)["programs"]
        self.assertNotIn("glass", rows)
        self.assertEqual(rows["hancea-glass"]["changes"], [{"kind": "cancel", "date": "2026-12-24"}])
        self.assertFalse(rows["veresti-glass"]["changes"])
        self.assertEqual(rows["veresti-rez"]["changes"][0]["to"], "2026-12-24")
        self.assertNotIn("PRIVATE", json.dumps(rows))

    def test_all_routes_offline(self):
        with patch("socket.getaddrinfo", side_effect=AssertionError("DNS")), patch(
                "socket.socket.connect", side_effect=AssertionError("network")):
            feeds = build_feeds(NOW)
        self.assertEqual(len(feeds), 143)
        self.assertTrue(all(f["generated_at"] == NOW.isoformat() for f in feeds.values()))
        self.assertTrue(all(f["through"] == "2027-04-14" for f in feeds.values()))

    def test_ritmic_directory(self):
        directory = coverage(AREAS)
        self.assertEqual(len(directory), 30)
        self.assertEqual({row["operator"] for row in directory}, {"Ritmic"})
        self.assertTrue(all(row["status"] == "published" for row in directory))
        self.assertCountEqual([key for row in directory for key in row["routes"]], AREAS.keys())
        self.assertNotIn("bilca", AREAS)
        self.assertNotIn("radauti-zona-1", AREAS)

    def test_county(self):
        self.assertEqual(len({r[0] for r in LOT}), 29)
        self.assertEqual(len(AREAS), 143)
        for key, area in AREAS.items():
            feed = build(key, NOW)
            actual = set(feed["labels"])
            if area["uat"] == "Suceava":
                self.assertEqual(actual, {"wet"})
            else:
                self.assertEqual(actual - {"green"}, {"black", "blue", "yellow"})
                self.assertEqual("green" in actual, area["uat"] in GLASS)
            self.assertTrue(all(p["scope"] == ("point" if p["bins"] == ["green"] else "door")
                                for p in feed["pickups"]))

    @patch.dict(CHANGES, clear=True)
    def test_distinct_routes(self):
        # Check each route against the current timetable, including ISO year rollover.
        start = NOW.date() + timedelta(days=1)
        days = [start + timedelta(days=i) for i in range(120)]
        by_name = {(a["uat"], a["name"]): slug for slug, a in AREAS.items()
                   if a["operator"] == "Ritmic"}
        for uat, names, residual, recycling, parity in LOT:
            for name in names or [uat]:
                feed = build(by_name[uat, name], NOW)
                self.assertEqual([p["date"] for p in feed["pickups"] if "black" in p["bins"]],
                                 [str(d) for d in days if d.isoweekday() == residual])
                expected = [str(d) for d in days if d.isoweekday() == recycling
                            and (parity == "all" or d.isocalendar().week % 2 == (parity == "odd"))]
                self.assertEqual([p["date"] for p in feed["pickups"] if p["bins"] == ["blue", "yellow"]],
                                 expected)
        for day, streets in STREETS.items():
            for street in streets:
                feed = build(by_name["Suceava", "Suceava · " + street], NOW)
                self.assertEqual([p["date"] for p in feed["pickups"]],
                                 [str(d) for d in days if WEEK[d.weekday()] == day])

    @patch.dict(CHANGES, clear=True)
    def test_veresti_villages(self):
        villages = {k for k, v in AREAS.items() if v["uat"] == "Verești"}
        self.assertEqual(villages, {"bursuceni", "corocaiesti", "veresti", "hancea"})
        weekdays, parity = pattern(GLASS["Verești"][0])
        start = NOW.date() + timedelta(days=1)
        days = [start + timedelta(days=i) for i in range(120)]
        expected = [str(d) for d in days if d.weekday() in weekdays
                    and (parity is None or d.isocalendar().week % 2 == parity)]
        for slug in villages:
            feed = build(slug, NOW)
            self.assertEqual(feed["source"], VERESTI_URL)
            self.assertEqual(feed["point_source"], GLASS["Verești"][1])
            self.assertEqual([p["date"] for p in feed["pickups"] if p["scope"] == "point"], expected)

    @patch.dict(CHANGES, clear=True)
    def test_iso_week_and_adjustments(self):
        self.assertEqual([d.isoformat() for d in dates("Marți · Săptămâni impare", NOW.date())][:3],
                         ["2026-12-15", "2026-12-29", "2027-01-05"])
        changes = [dict(kind="move", date="2026-12-09", to="2026-12-17"),
                   dict(kind="cancel", date="2026-12-16"),
                   dict(kind="extra", date="2026-12-18", note="PRIVATE")]
        fixture = {name: dict(AREAS[name], rules=[("Miercuri", ["black"])])
                   for name in ("veresti", "hancea")}
        with patch.dict(AREAS, fixture), patch.dict(CHANGES, {("veresti", ("black",)): changes}):
            feeds = build_feeds(NOW)
            exported = export_rules()
            self.assertNotIn("PRIVATE", json.dumps(exported))
            self.assertEqual(exported["changes"], [
                {"route": "veresti", "bins": ["black"], "kind": "move",
                 "date": "2026-12-09", "to": "2026-12-17"},
                {"route": "veresti", "bins": ["black"], "kind": "cancel", "date": "2026-12-16"},
                {"route": "veresti", "bins": ["black"], "kind": "extra", "date": "2026-12-18"}])
        feed = feeds["veresti"]
        self.assertEqual([(p["date"], p["change"]) for p in feed["pickups"]
                          if p["bins"] == ["black"]][:3],
                         [("2026-12-17", "move"), ("2026-12-18", "extra"), ("2026-12-23", None)])
        self.assertEqual(feeds["hancea"]["pickups"][0]["date"], "2026-12-16")
        self.assertNotIn("PRIVATE", json.dumps(feed))

    def test_separate_calendars(self):
        feed = build("veresti", NOW)
        for scope in ("door", "point"):
            ics = calendar(feed, "veresti", scope)
            events = Calendar.from_ical(ics).walk("VEVENT")
            self.assertTrue(events)
            self.assertEqual(len(events), len({e["uid"] for e in events}))
            for event in events:
                self.assertEqual(event["dtend"].dt - event["dtstart"].dt, timedelta(days=1))
                self.assertEqual("sticlă" in event["summary"], scope == "point")

    def test_unknown_schedule_fails_closed(self):
        with self.assertRaises(ValueError):
            pattern("Miercuri · doar în prima lună")
        with patch.dict(CHANGES, {("veresti", ("wet",)): []}), self.assertRaises(ValueError):
            build_feeds(NOW)
