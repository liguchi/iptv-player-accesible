import unittest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import wx
from models import Channel
from favorites_manager import FavoritesManager
from category_manager import CategoryManager
from ui.favorites_dialog import FavoritesDialog
from ui.channel_dialog import ChannelDialog
from ui.url_dialog import UrlDialog
from ui.shortcuts_dialog import ShortcutsDialog


class TestUIDialogs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = wx.App(False)

    @classmethod
    def tearDownClass(cls):
        cls.app.Destroy()

    def setUp(self):
        self.fav_mgr = FavoritesManager()
        self.cat_mgr = CategoryManager()
        self.channel = Channel(
            name="ESPN Deportes HD",
            url="http://example.com/espn.m3u8",
            group_title="Deportes Internacionales"
        )

    def test_shortcuts_dialog(self):
        dlg = ShortcutsDialog(None)
        self.assertIn("GUÍA DE ATAJOS", dlg.txt_guide.GetValue())
        dlg.Destroy()

    def test_url_dialog(self):
        dlg = UrlDialog(None, default_ua="TestUA")
        dlg.txt_url.SetValue("http://test.com/list.m3u")
        self.assertEqual(dlg.get_url(), "http://test.com/list.m3u")
        self.assertEqual(dlg.get_user_agent(), "TestUA")
        dlg.Destroy()

    def test_channel_dialog(self):
        dlg = ChannelDialog(None, self.channel, self.fav_mgr, self.cat_mgr)
        self.assertEqual(dlg.txt_name.GetValue(), "ESPN Deportes HD")
        self.assertEqual(dlg.txt_url.GetValue(), "http://example.com/espn.m3u8")
        dlg.Destroy()

    def test_favorites_dialog(self):
        dlg = FavoritesDialog(None, self.fav_mgr)
        self.assertGreater(dlg.list_box.GetCount(), 0)
        dlg.Destroy()


if __name__ == "__main__":
    unittest.main()
