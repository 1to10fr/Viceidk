import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

try:
    import _sandbox  # noqa: F401
except ModuleNotFoundError:
    from tests import _sandbox  # noqa: F401

from vice import roblox_game


class RobloxGameTests(unittest.TestCase):
    def _log(self, tmp: str, name: str, text: str, mtime: float) -> None:
        path = Path(tmp) / name
        path.write_text(text)
        os.utime(path, (mtime, mtime))

    def test_the_last_place_in_the_newest_log_wins(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self._log(tmp, "old.log", "joined placeId=111111", 1000)
            self._log(tmp, "new.log", "placeId: 222222\nlater\nplaceId=333333\n", 2000)
            self.assertEqual(roblox_game.current_place_id(Path(tmp)), "333333")

    def test_no_logs_or_no_place_is_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(roblox_game.current_place_id(Path(tmp)))
            self._log(tmp, "a.log", "nothing here", 1000)
            self.assertIsNone(roblox_game.current_place_id(Path(tmp)))
        self.assertIsNone(roblox_game.current_place_id(Path("/nonexistent/vice-test")))

    def test_a_name_is_looked_up_once_and_a_failure_is_not_repeated_at_once(self) -> None:
        roblox_game._names.clear()
        roblox_game._misses.clear()
        with mock.patch.object(roblox_game, "_fetch_name", return_value="Blox Fruits") as fetch:
            self.assertEqual(roblox_game.place_name("12345"), "Blox Fruits")
            self.assertEqual(roblox_game.place_name("12345"), "Blox Fruits")
            self.assertEqual(fetch.call_count, 1)
        with mock.patch.object(roblox_game, "_fetch_name", side_effect=OSError("offline")) as fetch:
            self.assertIsNone(roblox_game.place_name("99999"))
            self.assertIsNone(roblox_game.place_name("99999"))
            self.assertEqual(fetch.call_count, 1)
