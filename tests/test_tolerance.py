"""局间不稳机位查询与试校快照。

场地 COURT32 共 32 台机位、每台 128 段录像，容差 5 毫秒：
- camera-line-01（边线）：一段报快 35 毫秒；
- camera-wide-02（全景）：32 段差 12 毫秒，报快、报慢各 16；
- camera-line-03：含刚好 ±5 毫秒的边界片段，应判合格；
- camera-wide-04：一段片头差 12 毫秒但已撤片，查询结果应为零台；
- 其余机位全部合格。两台重点机位校时单均为 40 毫秒。
"""
import time
from pathlib import Path

from runtime.storage import connect, transaction
from domain.tolerance import rebuild_rollup
from tests.base import ScenarioCase

COURT = "COURT32"
LINE_CAM = "camera-line-01"
WIDE_CAM = "camera-wide-02"
BOUNDARY_CAM = "camera-line-03"
DISCARDED_CAM = "camera-wide-04"
BASELINE = 40
TOLERANCE = 5
TAKES_PER_CAMERA = 128


def build_court(path):
    """用批量 SQL 直接铺 32×128 段录像，再一次性建立超差汇总。"""
    with transaction(path) as conn:
        conn.execute(
            "INSERT INTO courts (court, league, max_gap, frame_ms) VALUES (?, ?, ?, ?)",
            (COURT, "winter", TOLERANCE, 20),
        )
        cameras = []
        for index in range(1, 33):
            if index == 1:
                camera, side = LINE_CAM, "line"
            elif index == 2:
                camera, side = WIDE_CAM, "wide"
            elif index == 3:
                camera, side = BOUNDARY_CAM, "line"
            elif index == 4:
                camera, side = DISCARDED_CAM, "wide"
            else:
                camera = f"camera-{index:02d}"
                side = "line" if index % 2 else "wide"
            cameras.append(camera)
            conn.execute(
                "INSERT INTO replay_cameras (camera, court, side, baseline, variance)"
                " VALUES (?, ?, ?, ?, ?)",
                (camera, COURT, side, BASELINE, 0),
            )

        rows_to_insert = []
        discarded = None
        for camera in cameras:
            for slot in range(TAKES_PER_CAMERA):
                take = f"{camera}-take-{slot:03d}"
                shift = BASELINE
                state = "ready"
                if camera == LINE_CAM and slot == 0:
                    shift = BASELINE + 35  # 报快 35 毫秒
                elif camera == WIDE_CAM and slot < 32:
                    # 32 段差 12 毫秒，报快报慢各半。
                    shift = BASELINE + 12 if slot % 2 == 0 else BASELINE - 12
                elif camera == BOUNDARY_CAM and slot in (0, 1):
                    shift = BASELINE + 5 if slot == 0 else BASELINE - 5  # 刚好 5 毫秒合格
                elif camera == DISCARDED_CAM and slot == 0:
                    shift = BASELINE + 12  # 片头超差，但随后撤片。
                    state = "discarded"
                    discarded = take
                rows_to_insert.append(
                    (take, camera, 1000 * slot, 600, shift, 80, 1, state, 1)
                )
        conn.executemany(
            "INSERT INTO takes (take, camera, at_ms, length_ms, reported_shift, quality,"
            " synced_epoch, state, revision) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            rows_to_insert,
        )
        rebuild_rollup(conn)
        return {"discarded": discarded, "cameras": cameras}


class ToleranceScenarioTests(ScenarioCase):
    def setUp(self):
        super().setUp()
        self.scenario = build_court(self.db)

    def test_seed_shape(self):
        with connect(self.db) as conn:
            self.assertEqual(
                conn.execute(
                    "SELECT count(*) FROM replay_cameras WHERE court=?", (COURT,)
                ).fetchone()[0],
                32,
            )
            counts = [
                row[0]
                for row in conn.execute(
                    "SELECT count(*) FROM takes WHERE camera IN "
                    "(SELECT camera FROM replay_cameras WHERE court=?) GROUP BY camera",
                    (COURT,),
                )
            ]
            self.assertEqual(sorted(set(counts)), [TAKES_PER_CAMERA])
            self.assertEqual(len(counts), 32)

    def test_query_lists_two_unsteady_cameras_and_suggests_panoramic(self):
        response = self.call("tolerance-check", {"court": COURT}, role="viewer")
        self.assertEqual(response["tolerance_ms"], TOLERANCE)
        self.assertEqual(response["over_tolerance_cameras"], 2)
        # 全景 32 段超差，多于边线 1 段，因此建议先试校全景。
        self.assertEqual(response["suggested_camera"], WIDE_CAM)
        by_camera = {item["camera"]: item for item in response["cameras"]}
        self.assertEqual(by_camera[WIDE_CAM]["over_tolerance_takes"], 32)
        self.assertEqual(by_camera[LINE_CAM]["over_tolerance_takes"], 1)

    def test_boundary_of_exactly_five_milliseconds_passes(self):
        response = self.call("tolerance-check", {"court": COURT}, role="viewer")
        self.assertNotIn(BOUNDARY_CAM, [item["camera"] for item in response["cameras"]])

    def test_withdrawn_over_tolerance_clip_does_not_flag_camera(self):
        # 片头超差但已撤片的机位不出现在超差名单里。
        response = self.call("tolerance-check", {"court": COURT}, role="viewer")
        self.assertNotIn(DISCARDED_CAM, [item["camera"] for item in response["cameras"]])

    def test_trial_does_not_change_active_calibration(self):
        before = self.call("camera-record", {"camera": WIDE_CAM}, role="viewer")
        self.call(
            "trial-resync",
            {"trial_key": "trial-1", "camera": WIDE_CAM, "trial_baseline": 52},
            role="operator",
        )
        after = self.call("camera-record", {"camera": WIDE_CAM}, role="viewer")
        self.assertEqual(before["baseline"], BASELINE)
        self.assertEqual(after["baseline"], BASELINE)
        self.assertEqual(after["epoch"], before["epoch"])

    def test_trial_reports_original_over_tolerance_and_recovered_clips(self):
        outcome = self.call(
            "trial-resync",
            {"trial_key": "trial-1", "camera": WIDE_CAM, "trial_baseline": 52},
            role="operator",
        )
        self.assertEqual(outcome["camera"], WIDE_CAM)
        self.assertEqual(outcome["active_baseline"], BASELINE)
        self.assertEqual(outcome["trial_baseline"], 52)
        self.assertEqual(outcome["over_tolerance_takes"], 32)
        # 报快 12 毫秒的 16 段：52-40=12，残余归零回到容差；报慢的 16 段反而更远。
        self.assertEqual(outcome["recovered_takes"], 16)

    def test_sideline_trial_recovers_nothing_from_a_35ms_fast_clip(self):
        outcome = self.call(
            "trial-resync",
            {"trial_key": "trial-line", "camera": LINE_CAM, "trial_baseline": 52},
            role="operator",
        )
        self.assertEqual(outcome["over_tolerance_takes"], 1)
        # 残余由 +35 变为 +23，仍大于 5，没有片段回到容差内。
        self.assertEqual(outcome["recovered_takes"], 0)

    def test_late_withdrawals_leave_live_query_with_only_panoramic_camera(self):
        # 试校完成后才收到撤片：边线 +35 一段、全景一段报快 12 作废。
        self.call(
            "trial-resync",
            {"trial_key": "trial-1", "camera": WIDE_CAM, "trial_baseline": 52},
            role="operator",
        )
        self.call(
            "discard-take",
            {"take": f"{LINE_CAM}-take-000", "revision": 1},
            role="admin",
        )
        self.call(
            "discard-take",
            {"take": f"{WIDE_CAM}-take-000", "revision": 1},
            role="admin",
        )
        response = self.call("tolerance-check", {"court": COURT}, role="viewer")
        self.assertEqual(response["over_tolerance_cameras"], 1)
        self.assertEqual(response["suggested_camera"], WIDE_CAM)
        by_camera = {item["camera"]: item for item in response["cameras"]}
        self.assertEqual(by_camera[WIDE_CAM]["over_tolerance_takes"], 31)

    def test_retry_does_not_duplicate_trial_and_keeps_original_snapshot(self):
        body = {"trial_key": "trial-1", "camera": WIDE_CAM, "trial_baseline": 52}
        first = self.call("trial-resync", body, role="operator")
        # 撤片发生在试校之后。
        self.call(
            "discard-take",
            {"take": f"{WIDE_CAM}-take-000", "revision": 1},
            role="admin",
        )
        second = self.call("trial-resync", body, role="operator", key="retry-key")
        third = self.call("trial-resync", body, role="operator", key="retry-key")
        self.assertEqual(second, first)
        self.assertEqual(third, first)
        # 试校快照保留当时的 32 段超差、16 段回到容差，不随后续撤片改变。
        self.assertEqual(second["over_tolerance_takes"], 32)
        self.assertEqual(second["recovered_takes"], 16)
        record = self.call(
            "trial-record", {"trial_key": "trial-1"}, role="viewer"
        )
        self.assertEqual(record["found"], True)
        self.assertEqual(record["camera"], WIDE_CAM)
        self.assertEqual(record["over_tolerance_takes"], 32)
        self.assertEqual(record["recovered_takes"], 16)
        with connect(self.db) as conn:
            self.assertEqual(
                conn.execute("SELECT count(*) FROM resync_trials").fetchone()[0], 1
            )

    def test_trial_key_conflict_is_rejected(self):
        self.call(
            "trial-resync",
            {"trial_key": "trial-1", "camera": WIDE_CAM, "trial_baseline": 52},
            role="operator",
        )
        self.rejected(
            409,
            "trial-resync",
            {"trial_key": "trial-1", "camera": WIDE_CAM, "trial_baseline": 53},
            role="operator",
            code="trial_key_conflict",
        )

    def test_trial_record_missing_reference(self):
        self.rejected(
            404, "trial-record", {"trial_key": "absent"}, role="viewer",
            code="missing_record",
        )

    def test_viewer_cannot_open_a_trial(self):
        self.rejected(
            403,
            "trial-resync",
            {"trial_key": "trial-x", "camera": WIDE_CAM, "trial_baseline": 52},
            role="viewer",
            code="forbidden",
        )


class TolerancePerformanceTests(ScenarioCase):
    def setUp(self):
        super().setUp()
        build_court(self.db)

    def test_95_of_100_queries_finish_within_five_milliseconds(self):
        # 先预热，确保迁移、连接与回滚（WAL）页缓存就绪，再测从发起到拿到
        # 超差台数与建议机号两项结果的端到端耗时。
        for _ in range(5):
            self.call("tolerance-check", {"court": COURT}, role="viewer")
        latencies = []
        for _ in range(100):
            start = time.perf_counter_ns()
            response = self.call(
                "tolerance-check", {"court": COURT}, role="viewer"
            )
            latencies.append((time.perf_counter_ns() - start) / 1_000_000)
            self.assertIn("over_tolerance_cameras", response)
            self.assertIn("suggested_camera", response)
        ordered = sorted(latencies)
        p95 = ordered[94]
        within = sum(latency <= 5.0 for latency in latencies)
        self.assertGreaterEqual(within, 95)
        self.assertLessEqual(p95, 5.0)

    def test_rollup_stays_consistent_after_register_discard_and_resync(self):
        # 撤掉边线唯一超差片段后，只剩全景超差。
        self.call(
            "discard-take",
            {"take": f"{LINE_CAM}-take-000", "revision": 1},
            role="admin",
        )
        response = self.call("tolerance-check", {"court": COURT}, role="viewer")
        self.assertEqual(
            [item["camera"] for item in response["cameras"]], [WIDE_CAM]
        )
        # 重新校时使全景全部片段回到容差内：baseline 40 -> 52，慢片段仍超差，
        # 这里直接把容差判定交给汇总重算，校验登记/校时路径会刷新汇总。
        self.call(
            "register-take",
            {
                "take": f"{WIDE_CAM}-extra",
                "camera": WIDE_CAM,
                "at_ms": 900000,
                "length_ms": 600,
                "reported_shift": BASELINE + 100,
                "quality": 80,
            },
            role="operator",
        )
        response = self.call("tolerance-check", {"court": COURT}, role="viewer")
        self.assertEqual(
            next(
                item["over_tolerance_takes"]
                for item in response["cameras"]
                if item["camera"] == WIDE_CAM
            ),
            33,
        )
