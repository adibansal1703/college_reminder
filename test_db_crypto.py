"""Checks the database encryption. Run with: python -m unittest test_db_crypto"""
import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import db_crypto
from config import config

NOTICE = "Submit the DBMS assignment on the portal by Friday 5 PM"


class DbCryptoTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = os.path.join(folder.name, "test.db")
        for patch in (
            mock.patch.object(config, "DB_PATH", self.db),
            mock.patch.object(db_crypto, "_last_saved", None),
            mock.patch.dict(os.environ, {"DB_ENCRYPTION_KEY": "a-long-random-test-key"}),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        self.add_notice(NOTICE)

    def add_notice(self, text):
        conn = sqlite3.connect(self.db)
        conn.execute("CREATE TABLE IF NOT EXISTS messages (text TEXT)")
        conn.execute("INSERT INTO messages VALUES (?)", (text,))
        conn.commit()
        conn.close()

    def test_saved_copy_hides_the_text_and_restores_exactly(self):
        self.assertTrue(db_crypto.save_if_changed())
        self.assertNotIn(b"DBMS", Path(db_crypto.encrypted_path()).read_bytes())
        original = Path(self.db).read_bytes()
        os.remove(self.db)
        db_crypto.restore()
        self.assertEqual(Path(self.db).read_bytes(), original)

    def test_saves_again_only_after_a_change(self):
        self.assertTrue(db_crypto.save_if_changed())
        self.assertFalse(db_crypto.save_if_changed())
        self.add_notice("Fee due on Monday")
        self.assertTrue(db_crypto.save_if_changed())

    def test_missing_key_stops_the_bot(self):
        db_crypto.save_if_changed()
        with mock.patch.dict(os.environ, {"DB_ENCRYPTION_KEY": ""}):
            with self.assertRaises(SystemExit):
                db_crypto.restore()

    def test_wrong_key_stops_the_bot(self):
        db_crypto.save_if_changed()
        with mock.patch.dict(os.environ, {"DB_ENCRYPTION_KEY": "a-different-key"}):
            with self.assertRaises(SystemExit):
                db_crypto.restore()

    def test_no_saved_copy_leaves_the_database_alone(self):
        before = Path(self.db).read_bytes()
        db_crypto.restore()
        self.assertEqual(Path(self.db).read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
