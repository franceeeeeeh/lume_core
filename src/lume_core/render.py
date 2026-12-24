from functools import lru_cache
import pygame as pg
from .scene import Layer


def fit(canvas, window):
    w, h = canvas
    W, H = window
    k = min(W / w, H / h)
    rect = pg.Rect(0, 0, max(1, round(w * k)), max(1, round(h * k)))
    rect.center = (W // 2, H // 2)
    return rect


def to_canvas(point, canvas, window):
    r = fit(canvas, window)
    if r.collidepoint(point):
        return ((point[0] - r.x) * canvas[0] / r.w, (point[1] - r.y) * canvas[1] / r.h)
    return None


@lru_cache(64)
def font(size, bold, face=None):
    if face:
        return pg.font.Font(face, size)
    return pg.font.SysFont("arial,liberationsans,dejavusans", size, bold)


@lru_cache(160)
def raster(kind, *args):
    if kind == "custom":
        factory, params = args
        return factory(*params)
    if kind == "text":
        value, size, color, bold, face = args
        return font(size, bold, face).render(value, True, color)
    if kind == "image":
        return pg.image.load(args[0])
    w, h, color, radius = args
    s = pg.Surface((w, h), pg.SRCALPHA)
    pg.draw.rect(s, color, s.get_rect(), border_radius=radius)
    return s


class Software:
    def __init__(self, screen, size):
        self.window = screen
        self.screen = pg.Surface(size)

    def draw(self, scene):
        self.screen.fill(scene.background)
        for n in scene.nodes:
            if n.alpha <= 0 or n.scale <= 0:
                continue
            if isinstance(n, Layer):
                n.software(self.screen, n)
                continue
            s = raster(*n.sprite())
            if n.scale != 1:
                s = pg.transform.smoothscale_by(s, n.scale)
            if n.alpha < 1:
                # smoothscale_by already returns a private surface.
                if n.scale == 1:
                    s = s.copy()
                s.set_alpha(round(255 * n.alpha))
            self.screen.blit(s, (round(n.x), round(n.y)))

        r = fit(self.screen.get_size(), self.window.get_size())
        self.window.fill("black")
        img = (
            self.screen
            if r.size == self.screen.get_size()
            else pg.transform.smoothscale(self.screen, r.size)
        )
        self.window.blit(img, r)


class GL:
    def __init__(self, size, scene):
        import moderngl as gl

        gl.init_context()
        c = self.ctx = gl.get_context()
        self.size = size
        self.layers = {n: n.opengl(c) for n in scene.nodes if isinstance(n, Layer)}
        print("ModernGL", c.info["GL_RENDERER"])
        c.enable(gl.BLEND)
        c.blend_func = gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA
        self.program = c.program(
            vertex_shader="""#version 330
            uniform vec4 box;
            out vec2 uv;
            void main(){
                uv = vec2(gl_VertexID & 1, gl_VertexID >> 1);
                vec2 p = box.xy + uv * box.zw;
                gl_Position = vec4(p*vec2(2,-2)+vec2(-1,1),0,1);
            }""",
            fragment_shader="""#version 330
            in vec2 uv;
            uniform sampler2D sprite;
            uniform float opacity;
            out vec4 pixel;
            void main(){
                vec4 s = texture(sprite,uv);
                pixel = vec4(s.rgb,s.a*opacity);
            }""",
        )
        self.vao = c.vertex_array(self.program, [])
        self.texture = lru_cache(160)(self.upload)
        c.gc_mode = "auto"

    def release(self):
        # Release GL names while their own SDL context is still current.
        if self.texture is None:
            return
        self.layers.clear()
        self.texture.cache_clear()
        self.texture = None  # break the cached bound-method cycle
        self.vao.release()
        self.program.release()
        self.ctx.release()

    def upload(self, key):
        s = raster(*key)
        t = self.ctx.texture(s.get_size(), 4, pg.image.tobytes(s, "RGBA"))
        t.repeat_x = t.repeat_y = False
        return t

    def draw(self, scene):
        c = self.ctx
        W, H = pg.display.get_window_size()
        r = fit(self.size, (W, H))
        c.viewport = (r.x, H - r.bottom, r.w, r.h)
        c.clear(0, 0, 0)
        c.clear(*pg.Color(scene.background).normalize(), viewport=c.viewport)
        w, h = self.size
        # A layer factory can capture the node, so weak keys alone are insufficient.
        if len(self.layers) == 1:
            # Stop on identity, even for a hidden layer.
            only = next(iter(self.layers))
            for node in scene.nodes:
                if node is only:
                    break
            else:
                self.layers.clear()
        elif self.layers:
            active = {n for n in scene.nodes if isinstance(n, Layer)}
            for removed in self.layers.keys() - active:
                del self.layers[removed]
        for n in scene.nodes:
            if n.alpha <= 0 or n.scale <= 0:
                continue
            if isinstance(n, Layer):
                if n not in self.layers:
                    self.layers[n] = n.opengl(c)
                self.layers[n](n, self.size)
                c.blend_func = c.SRC_ALPHA, c.ONE_MINUS_SRC_ALPHA
                continue
            if not all(raster(*n.sprite()).get_size()):
                continue
            t = self.texture(n.sprite())
            t.use()
            self.program["box"].value = (
                n.x / w,
                n.y / h,
                t.width * n.scale / w,
                t.height * n.scale / h,
            )
            self.program["opacity"].value = n.alpha
            self.vao.render(c.TRIANGLE_STRIP, vertices=4)


def open_window(size, backend, scene, window, fullscreen):
    flags = pg.FULLSCREEN if fullscreen else pg.RESIZABLE
    mode = pg.display.get_desktop_sizes()[0] if fullscreen else window
    if backend != "cpu":
        try:
            pg.display.gl_set_attribute(pg.GL_CONTEXT_MAJOR_VERSION, 3)
            pg.display.gl_set_attribute(pg.GL_CONTEXT_MINOR_VERSION, 3)
            pg.display.gl_set_attribute(
                pg.GL_CONTEXT_PROFILE_MASK, pg.GL_CONTEXT_PROFILE_CORE
            )
            pg.display.gl_set_attribute(
                pg.GL_CONTEXT_FLAGS, pg.GL_CONTEXT_FORWARD_COMPATIBLE_FLAG
            )
            pg.display.set_mode(mode, flags | pg.OPENGL | pg.DOUBLEBUF)
            return GL(size, scene)
        except Exception as error:
            if backend == "gl":
                raise
            print("Fallback Pygame:", error)
            pg.display.quit()
            pg.display.init()
    print("Pygame CPU")
    return Software(pg.display.set_mode(mode, flags), size)


def run(
    scene,
    size=(1280, 720),
    title="Lume",
    backend="auto",
    after_draw=None,
    fixed_dt=None,
    fullscreen=False,
    window_size=None,
):
    pg.display.init()
    pg.font.init()
    renderer = None
    try:
        window = window_size or size
        renderer = open_window(size, backend, scene, window, fullscreen)
        pg.display.set_caption(title)
        clock = pg.time.Clock()
        while True:
            scene.advance(fixed_dt or clock.tick(60) / 1000)
            for e in pg.event.get():
                if e.type == pg.QUIT or (e.type == pg.KEYDOWN and e.key == pg.K_ESCAPE):
                    return
                if e.type == pg.KEYDOWN and e.key == pg.K_F11:
                    if not fullscreen:
                        window = pg.display.get_window_size()
                    fullscreen = not fullscreen
                    if isinstance(renderer, GL):
                        renderer.release()
                    pg.display.quit()
                    pg.display.init()
                    renderer = open_window(size, backend, scene, window, fullscreen)
                    pg.display.set_caption(title)
                    continue
                if (
                    e.type in (pg.MOUSEMOTION, pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP)
                    and scene.pointer
                ):
                    scene.pointer(
                        e, to_canvas(e.pos, size, pg.display.get_window_size())
                    )
                if e.type == pg.KEYDOWN:
                    action = scene.keys.get(pg.key.name(e.key))
                    if action:
                        action()
            renderer.draw(scene)
            if after_draw:
                after_draw(renderer)
            pg.display.flip()
    finally:
        if isinstance(renderer, GL):
            renderer.release()
        font.cache_clear()
        raster.cache_clear()
        pg.quit()
