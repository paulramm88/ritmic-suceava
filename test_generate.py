import json
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta

from icalendar import Calendar
from generate import AREAS, build, build_feeds, calendar, dates, pattern
from county import LOT, coverage

NOW = datetime.fromisoformat("2026-12-15T22:15:00+00:00")
ROW = dict(type="Colectare", village="Verești", bins=["black"], body="Miercuri")


class Tests(unittest.TestCase):
    def test_civic_outage_does_not_refresh_old_dates_or_stop_other_areas(self):
        with patch("generate.fetch_items", side_effect=TimeoutError), patch(
                "generate.previous_feed", return_value={"generated_at": "old"}) as cached, patch("builtins.print"):
            feeds = build_feeds(NOW)
        self.assertEqual(cached.call_count, 4)
        self.assertEqual(feeds["hancea"]["generated_at"], "old")
        self.assertEqual(feeds["moara"]["generated_at"], NOW.isoformat())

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
            if area["uat"] == "Verești":
                continue
            feed = build([], key, NOW)
            actual = set(feed["labels"])
            if area["uat"] == "Suceava":
                self.assertEqual(actual, {"wet"})
            else:
                self.assertEqual(actual - {"green"}, {"black", "blue", "yellow"})
                self.assertEqual("green" in actual, area["uat"] in {"Liteni", "Salcea"})
            self.assertTrue(all(p["scope"] == ("point" if p["bins"] == ["green"] else "door")
                                for p in feed["pickups"]))

    def test_distinct_routes(self):
        def first(slug, key):
            return next(p["date"] for p in build([], slug, NOW)["pickups"] if key in p["bins"])
        self.assertEqual(first("prelipca", "black"), "2026-12-22")
        self.assertEqual(first("salcea", "black"), "2026-12-16")
        self.assertEqual(first("plopeni", "black"), "2026-12-17")
        self.assertEqual(first("mihoveni", "blue"), "2026-12-29")
        self.assertEqual(first("sfantu-ilie", "blue"), "2026-12-17")
        self.assertEqual(first("liteni", "green"), "2026-12-19")
        self.assertEqual(first("suceava-depoului", "wet"), "2026-12-21")

    def test_timezone_and_privacy(self):
        rows = [dict(ROW, phone="PRIVATE", title="PRIVATE"),
                dict(ROW, street="Viitorului", bins=["blue"]),
                dict(ROW, village="Hancea", bins=["blue"]),
                dict(ROW, collectionScope="business", bins=["blue"]),
                dict(ROW, type="Contact", bins=["blue"]),
                dict(ROW, closed=True, bins=["blue"])]
        feed = build(rows, "veresti", NOW)
        self.assertNotIn("PRIVATE", json.dumps(feed))
        self.assertEqual(feed["pickups"][0]["date"], "2026-12-16")
        self.assertTrue(all(p["bins"] == ["black"] for p in feed["pickups"]))
        self.assertEqual(feed["through"], "2027-04-14")

    def test_iso_week_and_adjustments(self):
        row = dict(ROW, body="Marți · Săptămâni impare")
        self.assertEqual([d.isoformat() for d in dates(row, NOW.date())][:3],
                         ["2026-12-15", "2026-12-29", "2027-01-05"])
        changes = [dict(kind="move", date="2026-12-09", to="2026-12-17"),
                   dict(kind="cancel", date="2026-12-16"),
                   dict(kind="extra", date="2026-12-18", note="PRIVATE")]
        feed = build([dict(ROW, collectionChanges=changes)], "veresti", NOW)
        self.assertEqual([(p["date"], p["change"]) for p in feed["pickups"][:3]],
                         [("2026-12-17", "move"), ("2026-12-18", "extra"), ("2026-12-23", None)])
        self.assertNotIn("PRIVATE", json.dumps(feed))

    def test_separate_calendars(self):
        glass = dict(ROW, village="Toată comuna", collectionScope="point",
                     body="Joi · Săptămâni pare", bins=["green"])
        feed = build([ROW, glass], "veresti", NOW)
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
        with self.assertRaises(ValueError):
            build([], "veresti", NOW)
