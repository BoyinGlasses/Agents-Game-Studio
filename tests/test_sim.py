"""Regression tests for simulation hardening (checks decoupling, pity validation, Windows shared locking)."""

from __future__ import annotations

import concurrent.futures
import errno
import io
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
from pathlib import Path
from unittest import mock

from ags.sim import _has_sim_placeholder, _lock_sim_receipts, run_simulation, simulation_preflight

ROOT = Path(__file__).resolve().parents[1]


class TestSimulationHardening(unittest.TestCase):
    """Verify `ags/sim.py` decoupling, `_sim_odds` bounds checks, and read-safe locking."""

    def test_importing_sim_does_not_import_ags_checks(self) -> None:
        proc = subprocess.run(
            [
                sys.executable,
                "-B",
                "-c",
                "import sys, ags.sim; assert 'ags.checks' not in sys.modules, 'ags.checks leaked'; print('OK')",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        self.assertEqual(proc.stdout.strip(), "OK")

        # Local placeholder regex preserves exact behavior
        for text in ("[To be designed]", "TODO: balance", "tbd", "to be designed"):
            self.assertTrue(_has_sim_placeholder({"note": text}), text)
        self.assertFalse(_has_sim_placeholder({"note": "concrete combat spec"}))

    def test_sim_odds_validates_soft_pity_start_bounds(self) -> None:
        invalid_specs = (
            {"base_rate": 0.006, "soft_pity_start": 0, "hard_pity": 90},
            {"base_rate": 0.006, "soft_pity_start": -5, "hard_pity": 90},
            {"base_rate": 0.006, "soft_pity_start": 91, "hard_pity": 90},
            {"base_rate": 0.006, "soft_pity": 0, "hard_pity": 90},
            {"base_rate": 0.006, "soft_pity": 60, "hard_pity": 50},
            {"base_rate": 0.006, "soft_pity_start": True, "hard_pity": 90},
        )
        for spec in invalid_specs:
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                run_simulation("odds", spec, write_receipt=False)

        valid_cases = (
            ({"base_rate": 0.006, "soft_pity_start": 1, "hard_pity": 90}, 1),
            ({"base_rate": 0.006, "soft_pity_start": 90, "hard_pity": 90}, 90),
            ({"base_rate": 0.02, "hard_pity": 50}, 50),
            ({"base_rate": 0.006, "hard_pity": 90}, 74),
        )
        for spec, expected_soft in valid_cases:
            with self.subTest(spec=spec):
                rec = run_simulation("odds", spec, write_receipt=False)
                self.assertEqual(rec["metrics"]["gacha_markov"]["soft_pity_start"], expected_soft)

    def test_lock_sim_receipts_supports_concurrent_readers_and_writer_backoff(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            (root / "project.yaml").write_text("genres: [fighting]\n", encoding="utf-8")
            run_simulation(
                "combat-ttk",
                {"attackers": [{"base_damage": 10}], "defenders": [{"hp": 50}]},
                root=root,
            )
            lock_path = root / ".ags" / "state" / "sim-receipt.lock"
            self.assertTrue(lock_path.is_file())

            # 1) Multiple read-only handles acquire shared locks simultaneously with zero EDEADLK
            with lock_path.open("rb") as r1, lock_path.open("rb") as r2:
                _lock_sim_receipts(r1, timeout=0.5)
                _lock_sim_receipts(r2, timeout=0.5)
                # Exclusive writer must observe real contention while readers hold shared locks
                expected_exc = OSError if sys.platform == "win32" else TimeoutError
                with lock_path.open("a+b") as w_blocked:
                    with self.assertRaises(expected_exc):
                        _lock_sim_receipts(w_blocked, timeout=0.05)

            # 2) Reader retries cleanly while a writer briefly holds an exclusive lock
            writer_locked = threading.Event()

            def _brief_writer() -> None:
                with lock_path.open("a+b") as w:
                    _lock_sim_receipts(w, timeout=1.0)
                    writer_locked.set()
                    time.sleep(0.06)

            t = threading.Thread(target=_brief_writer)
            t.start()
            self.assertTrue(writer_locked.wait(timeout=2.0))
            try:
                latest, summary = simulation_preflight(root, ["fighting"])
                self.assertEqual(latest["verdict"], "PASS")
                self.assertEqual(summary["verdict"], "PASS")
            finally:
                t.join(timeout=5.0)

            # 3) Concurrent simulation_preflight calls succeed cleanly across threads
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                futs = [pool.submit(simulation_preflight, root, ["fighting"]) for _ in range(8)]
                for fut in futs:
                    latest, summary = fut.result(timeout=5.0)
                    self.assertEqual((latest["verdict"], summary["verdict"]), ("PASS", "PASS"))

    def test_posix_flock_uses_lock_nb_backoff_and_raises_timeout_error(self) -> None:
        class _FakeLock(io.BytesIO):
            def __init__(self, writable_flag: bool) -> None:
                super().__init__()
                self._w = writable_flag

            def writable(self) -> bool:
                return self._w

        fake_fcntl = types.ModuleType("fcntl")
        fake_fcntl.LOCK_SH = 1
        fake_fcntl.LOCK_EX = 2
        fake_fcntl.LOCK_NB = 4

        # 1) Retries on transient EAGAIN and uses LOCK_EX|LOCK_NB vs LOCK_SH|LOCK_NB
        calls: list[int] = []

        def _transient_flock(_fd, op: int) -> None:
            calls.append(op)
            if len(calls) < 3:
                raise BlockingIOError(errno.EAGAIN, "temporarily unavailable")

        fake_fcntl.flock = _transient_flock
        with mock.patch("ags.sim.sys.platform", "linux"), mock.patch.dict(sys.modules, {"fcntl": fake_fcntl}):
            _lock_sim_receipts(_FakeLock(True), timeout=0.5)
            self.assertEqual(calls, [fake_fcntl.LOCK_EX | fake_fcntl.LOCK_NB] * 3)
            calls.clear()
            fake_fcntl.flock = lambda _fd, op: calls.append(op)
            _lock_sim_receipts(_FakeLock(False), timeout=0.5)
            self.assertEqual(calls, [fake_fcntl.LOCK_SH | fake_fcntl.LOCK_NB])

            # 2) Persistent EAGAIN raises TimeoutError when deadline expires
            def _always_busy(_fd, _op: int) -> None:
                raise BlockingIOError(errno.EAGAIN, "busy")

            fake_fcntl.flock = _always_busy
            t0 = time.monotonic()
            with self.assertRaises(TimeoutError):
                _lock_sim_receipts(_FakeLock(True), timeout=0.04)
            self.assertLess(time.monotonic() - t0, 1.0)

            # 3) Non-contention OSError re-raises immediately without waiting for timeout
            def _bad_fd(_fd, _op: int) -> None:
                raise OSError(errno.EBADF, "bad file descriptor")

            fake_fcntl.flock = _bad_fd
            with self.assertRaises(OSError) as ctx:
                _lock_sim_receipts(_FakeLock(True), timeout=5.0)
            self.assertEqual(ctx.exception.errno, errno.EBADF)


if __name__ == "__main__":
    unittest.main()
