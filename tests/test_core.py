"""Public regression tests using only Core and its runtime dependencies."""
import os
import tempfile
import unittest
from pathlib import Path

import pygame as pg
from lume_core import Image, Rect, Scene, Text, run, smooth
from lume_core.render import fit, to_canvas


class CoreTests(unittest.TestCase):
    def test_reversible_tracks(self):
        scene = Scene()
        node = scene.add(Rect(0, 0, 30, 30, "#ffffff"))
        for i in range(150):
            destination = 900 if i % 2 else 80
            start = node.x
            scene.animate(node, 1, x=destination)
            self.assertEqual(node.x, start)
            scene.advance(.01)
            self.assertAlmostEqual(node.x, start + (destination-start)*smooth(.01))
        scene.advance(1)
        self.assertEqual(node.x, 900)
        self.assertFalse(scene.tracks)

    def test_independent_tracks(self):
        scene = Scene()
        text = scene.add(Text("Hello", 0, 0, 24))
        scene.animate(text, 1, easing=lambda t: t, x=80, alpha=0)
        scene.advance(.25)
        self.assertEqual((text.x, text.alpha), (20, .75))
        scene.animate(text, .25, x=0)
        scene.advance(.25)
        self.assertEqual((text.x, text.alpha), (0, .5))
        with self.assertRaises(ValueError):
            scene.animate(text, 0, x=1)

    def test_canvas(self):
        self.assertEqual(fit((1280,720), (800,600)), pg.Rect(0,75,800,450))
        self.assertIsNone(to_canvas((5,20), (1280,720), (800,600)))
        self.assertEqual(to_canvas((400,300), (1280,720), (800,600)), (640,360))

    def test_composition_and_events(self):
        scene = Scene()
        pressed = []
        scene.bind("space", lambda: pressed.append(True))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "red.png"
            surface = pg.Surface((40, 40))
            surface.fill("red")
            pg.image.save(surface, str(path))
            scene.add(Image(path, 0, 0))
            scene.add(Rect(0, 0, 40, 40, "#0000ff", alpha=.5))
            scene.add(Text("Lume", 60, 40, 18))
            frames = []

            def check(renderer):
                frames.append(True)
                if hasattr(renderer, "ctx"):
                    rgb = renderer.ctx.screen.read(viewport=(10,169,1,1), components=3)
                else:
                    rgb = renderer.screen.get_at((10,10))
                self.assertIn(rgb[0], (127,128))
                self.assertIn(rgb[2], (127,128))
                self.assertLessEqual(len(frames), 2)
                key = pg.K_ESCAPE if pressed else pg.K_SPACE
                pg.event.post(pg.event.Event(pg.KEYDOWN, key=key))

            run(scene, size=(320,180), backend=os.environ.get("TEST_LUME","cpu"),
                fixed_dt=1/60, after_draw=check)
            self.assertEqual(pressed, [True])
            self.assertEqual(len(frames), 2)
