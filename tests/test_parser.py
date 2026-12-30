import unittest
import sys
import os

# Asegurar importación de módulos locales
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from m3u_parser import parse_m3u_lines
from models import Channel


class TestM3UParser(unittest.TestCase):
    def test_basic_m3u(self):
        sample = [
            "#EXTM3U",
            '#EXTINF:-1 tvg-id="espn1" tvg-name="ESPN HD" group-title="Deportes",ESPN HD Internacional',
            '#EXTVLCOPT:http-user-agent=MyUserAgent',
            'http://stream.test/espn.m3u8',
            '#EXTINF:-1 group-title="Noticias",CNN Noticias',
            'http://stream.test/cnn.ts'
        ]
        channels = parse_m3u_lines(sample)
        self.assertEqual(len(channels), 2)
        
        ch1 = channels[0]
        self.assertEqual(ch1.name, "ESPN HD Internacional")
        self.assertEqual(ch1.group_title, "Deportes")
        self.assertEqual(ch1.tvg_id, "espn1")
        self.assertEqual(ch1.http_user_agent, "MyUserAgent")
        self.assertEqual(ch1.url, "http://stream.test/espn.m3u8")

        ch2 = channels[1]
        self.assertEqual(ch2.name, "CNN Noticias")
        self.assertEqual(ch2.group_title, "Noticias")
        self.assertEqual(ch2.url, "http://stream.test/cnn.ts")

    def test_extgrp_override(self):
        sample = [
            '#EXTINF:-1,Canal Pelicula',
            '#EXTGRP:Cine y Series',
            'http://stream.test/cine.m3u8'
        ]
        channels = parse_m3u_lines(sample)
        self.assertEqual(len(channels), 1)
        self.assertEqual(channels[0].group_title, "Cine y Series")


if __name__ == "__main__":
    unittest.main()
