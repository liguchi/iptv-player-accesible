import unittest
import sys
import os
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from favorites_manager import FavoritesManager
from models import Channel


class TestFavoritesManager(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
        self.tmp.close()
        self.fm = FavoritesManager(storage_path=self.tmp.name)

    def tearDown(self):
        if os.path.exists(self.tmp.name):
            os.remove(self.tmp.name)

    def test_create_and_manage_lists(self):
        self.assertTrue(self.fm.create_list("Deportes"))
        self.assertTrue(self.fm.create_list("Noticias"))
        self.assertIn("Deportes", self.fm.get_list_names())
        self.assertIn("Noticias", self.fm.get_list_names())

        ch1 = Channel(name="ESPN", url="http://espn.stream", group_title="Sports")
        ch2 = Channel(name="BBC", url="http://bbc.stream", group_title="News")

        # Add ch1 to Deportes
        self.fm.add_channel("Deportes", ch1)
        self.assertTrue(self.fm.is_in_list("Deportes", ch1.id))
        self.assertFalse(self.fm.is_in_list("Noticias", ch1.id))

        # Add ch1 to Noticias as well
        self.fm.add_channel("Noticias", ch1)
        self.assertEqual(len(self.fm.get_lists_containing_channel(ch1.id)), 2)

        # Export and re-import
        m3u_tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".m3u")
        m3u_tmp.close()
        try:
            self.fm.export_to_m3u("Deportes", m3u_tmp.name)
            self.assertTrue(os.path.getsize(m3u_tmp.name) > 0)
            
            # Import into a new list
            count = self.fm.import_from_m3u(m3u_tmp.name, "Deportes Copia")
            self.assertEqual(count, 1)
            self.assertTrue(self.fm.is_in_list("Deportes Copia", ch1.id))
        finally:
            if os.path.exists(m3u_tmp.name):
                os.remove(m3u_tmp.name)


if __name__ == "__main__":
    unittest.main()
