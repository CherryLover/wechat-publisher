"""新文章写完提醒：刚创建的页面只提醒一次，旧页面的状态变更不提醒"""

import asyncio
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from src import notion_webhook as wh


def _page(age: timedelta, title: str = "test") -> dict:
    created = datetime.now(timezone.utc) - age
    return {
        "created_time": created.strftime("%Y-%m-%dT%H:%M:00.000Z"),
        "properties": {"标题": {"type": "title", "title": [{"plain_text": title}]}},
    }


class TestWrittenNotify(unittest.TestCase):
    def setUp(self):
        wh._seen_events.clear()

    def _run(self, page: dict, times: int = 1) -> AsyncMock:
        source = MagicMock(get_page=AsyncMock(return_value=page))
        notified = AsyncMock()
        with patch.object(wh, "_get_source", return_value=source), \
                patch.object(wh, "notify_event", notified):
            for _ in range(times):
                asyncio.run(wh._announce_written("u1", "page-1"))
        return notified

    def test_fresh_page_notifies_once(self):
        notified = self._run(_page(timedelta(minutes=1)), times=3)
        notified.assert_awaited_once()
        event, _, body = notified.await_args.args
        self.assertEqual(event, "written")
        self.assertIn("test", body)

    def test_old_page_is_silent(self):
        self._run(_page(timedelta(hours=2))).assert_not_awaited()

    def test_written_event_enabled_by_default(self):
        from src import tenant
        self.assertTrue(tenant.TENANT_DEFAULTS["notify"]["events"]["written"])


if __name__ == "__main__":
    unittest.main()
