"""Exercise callback and buffer lifetime on a real GL context."""

import gc
import os
import unittest
import weakref
import pygame as pg
from lume_core import Scene, Layer, Rect, run
from lume_core.render import open_window
@unittest.skipUnless(os.environ.get("TEST_LUME") == "gl", "Use TEST_LUME=gl")
class LayerLifetime(unittest.TestCase):
    def setUp(self):
        pg.display.init()
        pg.font.init()
        self.scene = Scene()
        self.refs = []
        self.calls = []
        self.contexts = []

    def tearDown(self):
        pg.quit()

    def make(self):
        # The callback deliberately captures both its own node and a real buffer.
        node = Layer(0, 0, None, None)

        def build(ctx):
            buf = ctx.buffer(b"abcd")
            self.contexts.append(ctx)

            def draw(n, size):
                self.assertIs(n, node)
                self.assertEqual(buf.read(), b"abcd")
                self.calls.append(1)

            self.refs.append((weakref.ref(node), weakref.ref(draw), weakref.ref(buf)))
            return draw

        node.opengl = build
        return node

    def test_remove_hide_reinsert(self):
        s = self.scene
        n = s.add(self.make())
        r = open_window((320, 180), "gl", s, (320, 180), False)
        r.draw(s)
        n.alpha = 0
        r.draw(s)
        self.assertEqual(len(self.calls), 1)
        self.assertIn(n, r.layers)
        n.alpha = 1
        s.nodes.remove(n)
        s.add(n)
        r.draw(s)
        self.assertEqual(len(self.refs), 1)
        s.nodes.clear()
        r.draw(s)
        gc.collect()
        self.assertFalse(r.layers)
        self.assertIsNone(self.refs[0][1]())
        self.assertIsNone(self.refs[0][2]())
        s.add(n)
        r.draw(s)
        self.assertEqual(len(self.refs), 2)
        # Equal node count, replacement at the same index, then several layers.
        s.nodes[0] = self.make()
        r.draw(s)
        self.assertNotIn(n, r.layers)
        s.add(self.make())
        s.add(Rect(0, 0, 4, 4, "red"))
        r.draw(s)
        self.assertEqual(len(r.layers), 2)
        s.nodes.pop(0)
        r.draw(s)
        self.assertEqual(len(r.layers), 1)
        self.assertEqual(r.ctx.error, "GL_NO_ERROR")

    def test_repeated_release(self):
        s = self.scene
        r = open_window((320, 180), "gl", s, (320, 180), False)
        for i in range(300):
            s.nodes[:] = [self.make()]
            r.draw(s)
            self.assertEqual(len(r.layers), 1)
        s.nodes.clear()
        r.draw(s)
        gc.collect()
        self.assertFalse(r.layers)
        self.assertTrue(all(ref() is None for group in self.refs for ref in group))
        self.assertEqual(r.ctx.error, "GL_NO_ERROR")

    def test_close_then_reopen(self):
        s = Scene()
        s.add(Rect(0, 0, 20, 20, "red"))
        weak = []

        def check(r):
            gc.collect()
            self.assertEqual(r.ctx.error, "GL_NO_ERROR")
            weak.append(weakref.ref(r))
            pg.event.post(pg.event.Event(pg.QUIT))

        for _ in range(2):
            run(s, size=(320, 180), backend="gl", after_draw=check, fixed_dt=0.02)
            self.assertIsNone(weak[-1]())

    def test_f11_rebuild(self):
        n = self.scene.add(self.make())

        def check(r):
            i = len(self.calls)
            self.assertIs(self.contexts[-1], r.ctx)
            self.assertIsNotNone(self.refs[-1][1]())
            self.assertIn(n, r.layers)
            self.assertEqual(r.ctx.error, "GL_NO_ERROR")
            self.assertEqual(len(self.refs), i)
            if i > 1:
                self.assertIsNot(self.contexts[-1], self.contexts[-2])
                self.assertIsNone(self.refs[-2][1]())
                self.assertIsNone(self.refs[-2][2]())
            pg.event.post(
                pg.event.Event(pg.KEYDOWN, key=pg.K_F11 if i < 3 else pg.K_ESCAPE)
            )

        run(
            self.scene, size=(320, 180), backend="gl", after_draw=check, fixed_dt=1 / 60
        )
        self.assertEqual(len(self.calls), 3)
        self.assertIsNone(self.refs[-1][1]())
        self.assertIsNone(self.refs[-1][2]())
