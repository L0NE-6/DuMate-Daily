import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import dumate_daily as dd

BASE = "https://console.bce.baidu.com"
COOKIE = "bce-sessionid=session-secret; bce-user-info=csrf-secret"


def account():
    return {"note": "acct1", "cookie_header": COOKIE, "csrf": "csrf-secret",
            "secrets": ["session-secret", "csrf-secret"]}


class FakeRequest:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def __call__(self, session, method, url, *, headers, secrets, json_body=None):
        self.calls.append((method, url, json_body))
        for suffix, response in self.routes.items():
            if url.endswith(suffix) or suffix in url:
                if isinstance(response, list):
                    value = response.pop(0)
                else:
                    value = response
                if isinstance(value, dd.APIError):
                    raise value
                return value, 200
        raise AssertionError("unexpected url: %s" % url)


class NewbieTaskTests(unittest.TestCase):
    def test_complete_three_steps_and_readback(self):
        routes = {
            dd.NEWBIE_TASK_STATUS_PATH: [
                {"stage": "not_started", "popup_closed": False},
                {"stage": "completed", "popup_closed": True},
            ],
            dd.NEWBIE_TASK_OPTIONS_PATH: {
                "personas": [{"option_key": "p1", "option_name": "科研搭子"}],
                "styles": [{"option_key": "s1", "option_name": "简洁"}],
                "titles": [{"option_key": "t1", "option_name": "小搭"}],
                "skill_packs": [{"option_key": "k1", "skills": ["skill-a"]}],
            },
            dd.NEWBIE_TASK_PROGRESS_PATH: {"ok": True},
            dd.NEWBIE_TASK_ACTION_PATH: {"ok": True},
        }
        fake = FakeRequest(routes)
        with mock.patch.object(dd, "_request_json", side_effect=fake):
            result = dd.run_newbie_task(mock.MagicMock(), BASE, account(), ["session-secret"])
        self.assertTrue(result["ok"], result)
        self.assertEqual("claimed", result["status"])
        self.assertEqual("not_started", result["stage_before"])
        self.assertEqual("completed", result["stage_after"])
        progress = [body for method, url, body in fake.calls if url.endswith(dd.NEWBIE_TASK_PROGRESS_PATH)]
        self.assertEqual([1, 2, 3], [item["stage"] for item in progress])
        self.assertEqual(["p1"], progress[0]["personas"])
        self.assertEqual(["s1"], progress[0]["styles"])
        self.assertEqual(["t1"], progress[0]["titles"])
        self.assertEqual(["k1"], progress[1]["skills"])
        action = [body for method, url, body in fake.calls if url.endswith(dd.NEWBIE_TASK_ACTION_PATH)]
        self.assertEqual({"task_type": "newbie_task", "action": "task_complete"}, action[0])

    def test_completed_is_done_without_writes(self):
        fake = FakeRequest({dd.NEWBIE_TASK_STATUS_PATH: {"stage": "completed"}})
        with mock.patch.object(dd, "_request_json", side_effect=fake):
            result = dd.run_newbie_task(mock.MagicMock(), BASE, account(), [])
        self.assertEqual("done", result["status"])
        self.assertEqual(1, len(fake.calls))

    def test_dry_run_only_reads_status(self):
        fake = FakeRequest({dd.NEWBIE_TASK_STATUS_PATH: {"stage": "install_skill"}})
        with mock.patch.object(dd, "_request_json", side_effect=fake):
            result = dd.run_newbie_task(mock.MagicMock(), BASE, account(), [], dry_run=True)
        self.assertTrue(result["ok"])
        self.assertEqual("dry_run", result["status"])
        self.assertEqual("install_skill", result["stage_before"])
        self.assertEqual(1, len(fake.calls))

    def test_resumes_from_current_stage(self):
        routes = {
            dd.NEWBIE_TASK_STATUS_PATH: [
                {"stage": "install_skill"},
                {"stage": "completed"},
            ],
            dd.NEWBIE_TASK_OPTIONS_PATH: {},
            dd.NEWBIE_TASK_PROGRESS_PATH: {"ok": True},
            dd.NEWBIE_TASK_ACTION_PATH: {"ok": True},
        }
        fake = FakeRequest(routes)
        with mock.patch.object(dd, "_request_json", side_effect=fake):
            result = dd.run_newbie_task(mock.MagicMock(), BASE, account(), [])
        self.assertEqual("claimed", result["status"])
        progress = [body for method, url, body in fake.calls if url.endswith(dd.NEWBIE_TASK_PROGRESS_PATH)]
        self.assertEqual([2, 3], [item["stage"] for item in progress])

    def test_api_error_is_reported(self):
        fake = FakeRequest({dd.NEWBIE_TASK_STATUS_PATH: dd.APIError("AUTH_EXPIRED", "expired")})
        with mock.patch.object(dd, "_request_json", side_effect=fake):
            result = dd.run_newbie_task(mock.MagicMock(), BASE, account(), [])
        self.assertFalse(result["ok"])
        self.assertEqual("AUTH_EXPIRED", result["error"]["code"])


class ShareRewardTests(unittest.TestCase):
    def test_claim_reports_reward_count(self):
        fake = FakeRequest({dd.SHARE_REWARD_CLAIM_PATH: {"rewardCount": 5, "totalPoints": 120}})
        with mock.patch.object(dd, "_request_json", side_effect=fake):
            result = dd.run_share_reward(mock.MagicMock(), BASE, account(), [])
        self.assertTrue(result["ok"])
        self.assertEqual("claimed", result["status"])
        self.assertEqual(5, result["reward_count"])
        self.assertEqual(120, result["total_points"])

    def test_zero_reward_is_done(self):
        fake = FakeRequest({dd.SHARE_REWARD_CLAIM_PATH: {"rewardCount": 0, "totalPoints": 100}})
        with mock.patch.object(dd, "_request_json", side_effect=fake):
            result = dd.run_share_reward(mock.MagicMock(), BASE, account(), [])
        self.assertEqual("done", result["status"])

    def test_dry_run_reads_profile_only(self):
        fake = FakeRequest({dd.SHARE_PROFILE_PATH: {"role": "creator", "dailyReward": 3, "firstReward": 10}})
        with mock.patch.object(dd, "_request_json", side_effect=fake):
            result = dd.run_share_reward(mock.MagicMock(), BASE, account(), [], dry_run=True)
        self.assertTrue(result["ok"])
        self.assertEqual("dry_run", result["status"])
        self.assertEqual("creator", result["role"])
        self.assertEqual(3, result["daily_reward"])
        self.assertEqual(1, len(fake.calls))


if __name__ == "__main__":
    unittest.main()
