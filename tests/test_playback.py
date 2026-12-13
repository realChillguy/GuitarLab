"""Exercise Windows playback without relying on loudspeaker volume."""

import sys
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import audio


@unittest.skipUnless(audio.winsound, "Windows audio required")
class PlaybackTests(unittest.TestCase):
    def test_stop_interrupts_long_audio_and_allows_immediate_replay(self):
        player = audio.Player()
        self.addCleanup(player.stop)
        started = threading.Event()
        finished = threading.Event()
        results = []
        play_sound = audio.winsound.PlaySound

        def observe(source, flags):
            if source is not None:
                started.set()
            return play_sound(source, flags)

        def completed(token, error):
            results.append((token, error))
            finished.set()

        with patch.object(audio.winsound, "PlaySound", side_effect=observe):
            player.play([((60,), 2.4)], 0, completed)
            self.assertTrue(started.wait(3), results)
            time.sleep(0.15)
            start = time.monotonic()
            player.stop()
            self.assertLess(time.monotonic() - start, 0.5)
            token = player.play([((64,), 0.12)], 0, completed)
            self.assertTrue(finished.wait(1.2))
            self.assertEqual(results, [(token, None)])
