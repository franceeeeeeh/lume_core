from dataclasses import dataclass


def smooth(t):
    return t * t * (3 - 2 * t)


@dataclass(eq=False)
class Node:
    x: float
    y: float
    alpha: float = 1
    scale: float = 1


class Text(Node):
    def __init__(self, value, x, y, size, color="#ffffff", bold=False, face=None, **kw):
        super().__init__(x, y, **kw)
        self.value, self.size, self.color, self.bold = value, size, color, bold
        self.face = str(face) if face else None

    def sprite(self):
        return ("text", str(self.value), self.size, self.color, self.bold, self.face)


class Image(Node):
    def __init__(self, path, x, y, **kw):
        super().__init__(x, y, **kw)
        self.path = path

    def sprite(self):
        return ("image", str(self.path))


class Rect(Node):
    def __init__(self, x, y, w, h, color, radius=0, **kw):
        super().__init__(x, y, **kw)
        self.style = ("rect", w, h, color, radius)

    def sprite(self):
        return self.style


class Scene:
    def __init__(self, background="#101522"):
        self.background = background
        self.nodes = []
        self.tracks = {}
        self.keys = {}
        self.pointer = None

    def add(self, node):
        self.nodes.append(node)
        return node

    def bind(self, key, callback):
        self.keys[key] = callback

    def animate(self, node, seconds, easing=smooth, **targets):
        if seconds <= 0:
            raise ValueError("Duration must be positive")
        for field, end in targets.items():
            start = getattr(node, field)
            self.tracks[node, field] = (0, seconds, start, end, easing)

    def advance(self, dt):
        for key, (elapsed, duration, a, b, ease) in self.tracks.copy().items():
            elapsed += dt
            node, field = key
            if elapsed >= duration:
                setattr(node, field, b)
                del self.tracks[key]
            else:
                setattr(node, field, a + (b - a) * ease(elapsed / duration))
                self.tracks[key] = elapsed, duration, a, b, ease
        self.update(dt)

    def update(self, dt):
        pass


class Layer(Node):
    """A persistent procedural layer. A factory can allocate per-context resources."""

    def __init__(self, x, y, software, opengl, **kwargs):
        super().__init__(x, y, **kwargs)
        self.software = software
        self.opengl = opengl
