import json
import tempfile
import unittest
from pathlib import Path

from scripts import resolve_devices as rd


class TestResolveDevices(unittest.TestCase):
    def test_parse_device_file_and_filter(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "device.txt"
            p.write_text("# header\nshennong 16\nfuxi 16\ndada 17 global\nfuxi 16\n", encoding="utf-8")
            entries = rd.parse_device_file(p)
            self.assertEqual(len(entries), 3)
            self.assertEqual(entries[0], {"model": "shennong", "android": "16", "region": "CHINA"})
            self.assertEqual(entries[2], {"model": "dada", "android": "17", "region": "GLOBAL"})

            filtered = rd.parse_device_file(p, filter_devices="fuxi, dada")
            self.assertEqual([e["model"] for e in filtered], ["fuxi", "dada"])

    def test_parse_device_file_supports_multiple_androids_per_line(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "device.txt"
            p.write_text(
                "pudding 16 15\n"
                "fuxi 16,15 global\n"
                "cupid 15\n"
                "pudding 16\n",
                encoding="utf-8",
            )
            entries = rd.parse_device_file(p)
            self.assertEqual(
                entries,
                [
                    {"model": "pudding", "android": "16", "region": "CHINA"},
                    {"model": "pudding", "android": "15", "region": "CHINA"},
                    {"model": "fuxi", "android": "16", "region": "GLOBAL"},
                    {"model": "fuxi", "android": "15", "region": "GLOBAL"},
                    {"model": "cupid", "android": "15", "region": "CHINA"},
                ],
            )

            filtered = rd.parse_device_file(p, filter_devices="pudding")
            self.assertEqual(
                filtered,
                [
                    {"model": "pudding", "android": "16", "region": "CHINA"},
                    {"model": "pudding", "android": "15", "region": "CHINA"},
                ],
            )

    def test_multi_android_build_matrix_and_state_tracking(self) -> None:
        entries = [
            {"model": "fuxi", "android": "16", "region": "CHINA"},
            {"model": "fuxi", "android": "15", "region": "CHINA"},
        ]

        def fake_resolver(model, android_major=None, region="CHINA"):
            ver = "OS3.0.310.0.WMCCNXM" if android_major == "16" else "OS2.0.210.0.VMCCNXM"
            return {
                "model": model,
                "android": android_major or "16",
                "region": region,
                "version": ver,
                "url": f"https://example/{model}_{android_major}.zip",
            }

        # Already built A16, so only A15 should be queued
        state = {
            rd.state_key("fuxi", "16", "CHINA"): {"version": "OS3.0.310.0.WMCCNXM"},
        }
        res = rd.build_matrix(entries, state, force=False, limit=0, resolver=fake_resolver)
        self.assertEqual(len(res["matrix"]), 1)
        self.assertEqual(res["matrix"][0]["android"], "15")
        self.assertEqual(res["matrix"][0]["version"], "OS2.0.210.0.VMCCNXM")

        # Force queues both A16 and A15 and records them independently
        res_all = rd.build_matrix(entries, state, force=True, limit=0, resolver=fake_resolver)
        self.assertEqual(len(res_all["matrix"]), 2)
        jobs = [
            {"name": "Build fuxi (OS3.0.310.0.WMCCNXM) / build", "conclusion": "success"},
            {"name": "Build fuxi (OS2.0.210.0.VMCCNXM) / build", "conclusion": "success"},
        ]
        out = rd.record_successful_jobs(res_all["matrix"], jobs, {})
        self.assertEqual(len(out["succeeded"]), 2)
        self.assertEqual(out["state"][rd.state_key("fuxi", "16", "CHINA")]["version"], "OS3.0.310.0.WMCCNXM")
        self.assertEqual(out["state"][rd.state_key("fuxi", "15", "CHINA")]["version"], "OS2.0.210.0.VMCCNXM")

    def test_resolve_latest_rom_numeric_sort_and_android_filter(self) -> None:
        fake_data = {
            "branches": [
                {
                    "zone": "1",
                    "branchCode": "shennong",
                    "idtag": "CnOO",
                    "roms": {
                        "OS3.0.9.0.WNBCNXM": {
                            "os": "OS3.0.9.0.WNBCNXM",
                            "android": "16.0",
                            "recovery": "shennong-ota_full-OS3.0.9.0.WNBCNXM-user-16.0.zip",
                        },
                        "OS3.0.310.0.WNBCNXM": {
                            "os": "OS3.0.310.0.WNBCNXM",
                            "android": "16.0",
                            "recovery": "shennong-ota_full-OS3.0.310.0.WNBCNXM-user-16.0.zip",
                        },
                        "OS4.0.2.0.XNBCNXM": {
                            "os": "OS4.0.2.0.XNBCNXM",
                            "android": "17.0",
                            "recovery": "shennong-ota_full-OS4.0.2.0.XNBCNXM-user-17.0.zip",
                        },
                    },
                }
            ]
        }
        pkg16 = rd.resolve_latest_rom("shennong", android_major="16", region="CHINA", device_data=fake_data)
        self.assertIsNotNone(pkg16)
        assert pkg16 is not None
        self.assertEqual(pkg16["version"], "OS3.0.310.0.WNBCNXM")
        self.assertIn("bkt-sgp-miui-ota-update-alisgp", pkg16["url"])

        pkg_latest = rd.resolve_latest_rom("shennong", android_major=None, region="CHINA", device_data=fake_data)
        self.assertIsNotNone(pkg_latest)
        assert pkg_latest is not None
        self.assertEqual(pkg_latest["version"], "OS4.0.2.0.XNBCNXM")

    def test_build_matrix_skips_unchanged_and_honors_force_and_limit(self) -> None:
        entries = [
            {"model": "fuxi", "android": "16", "region": "CHINA"},
            {"model": "shennong", "android": "16", "region": "CHINA"},
            {"model": "dada", "android": "16", "region": "CHINA"},
        ]

        def fake_resolver(model, android_major=None, region="CHINA"):
            return {
                "model": model,
                "android": android_major or "16",
                "region": region,
                "version": f"OS3.0.10.0.{model.upper()}",
                "url": f"https://example/{model}.zip",
            }

        state = {
            rd.state_key("fuxi", "16", "CHINA"): {"version": "OS3.0.10.0.FUXI"},
        }
        res = rd.build_matrix(entries, state, force=False, limit=0, resolver=fake_resolver)
        self.assertEqual(res["up_to_date"], ["fuxi"])
        self.assertEqual([x["model"] for x in res["matrix"]], ["shennong", "dada"])

        res_limited = rd.build_matrix(entries, state, force=True, limit=2, resolver=fake_resolver)
        self.assertEqual(res_limited["count"], 2)
        self.assertEqual(res_limited["total_pending"], 3)

    def test_record_successful_jobs_only_saves_success(self) -> None:
        matrix_items = [
            {"model": "fuxi", "android": "16", "region": "CHINA", "version": "OS3.0.310.0.WMCCNXM", "url": "https://a"},
            {"model": "shennong", "android": "16", "region": "CHINA", "version": "OS3.0.310.0.WNBCNXM", "url": "https://b"},
            {"model": "dada", "android": "16", "region": "CHINA", "version": "OS3.0.307.0.WOCCNXM", "url": "https://c"},
        ]
        jobs = [
            {"name": "Build fuxi (OS3.0.310.0.WMCCNXM) / build", "conclusion": "success"},
            {"name": "Build shennong (OS3.0.310.0.WNBCNXM) / build", "conclusion": "failure"},
            {"name": "Build dada (OS3.0.307.0.WOCCNXM) / build", "conclusion": "cancelled"},
        ]
        out = rd.record_successful_jobs(matrix_items, jobs, {})
        self.assertEqual(len(out["succeeded"]), 1)
        self.assertEqual(len(out["failed"]), 1)
        self.assertEqual(len(out["cancelled"]), 1)
        self.assertIn(rd.state_key("fuxi", "16", "CHINA"), out["state"])
        self.assertNotIn(rd.state_key("shennong", "16", "CHINA"), out["state"])
        self.assertNotIn(rd.state_key("dada", "16", "CHINA"), out["state"])


if __name__ == "__main__":
    unittest.main()
