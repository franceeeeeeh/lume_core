# Lume Core API · 0.5.0rc1

## Scene and nodes

Create a `Scene(background="#101522")`. Coordinates are in logical pixels
from the top left. Positive y points down. `scene.add(node)` appends a node
and returns it. Later nodes cover earlier ones. Use `scene.nodes.remove(node)`
to stop drawing it. Existing animations may retain it until completion.

| Constructor | Behavior |
| --- | --- |
| `Text(value, x, y, size, color="#ffffff", bold=False, face=None)` | Single line. Assign to `value` to change it. Pass a local font path as `face`. With a file, select the desired weight in that file. |
| `Image(path, x, y)` | Local image loaded on first draw. Relative paths resolve from the working directory. |
| `Rect(x, y, w, h, color, radius=0)` | Solid rectangle with optional rounded corners. Use positive integer dimensions. |
| `Layer(x, y, software, opengl)` | Procedural node with callbacks for each renderer. |

All four accept `alpha=1` and `scale=1`. Keep alpha between 0 and 1.
Position, alpha and scale are mutable. Nodes at zero opacity or scale
are skipped. Built-in sprites scale from the top left.

## Time and input

`scene.animate(node, seconds, easing=smooth, **targets)` schedules numeric
properties. Duration must be positive. A replacement starts from the
current value of that property. Other tracks keep running. Easing maps
progress in [0, 1] to an interpolation factor. Use `lambda t: t` for
linear motion. The renderer calls `scene.advance(dt)` each frame, which
updates tracks before calling your override of `scene.update(dt)`.

```python
from lume_core import Rect, Scene

scene = Scene()
dot = scene.add(Rect(30, 30, 24, 24, "#77DBFF", radius=12))
scene.bind("space", lambda: scene.animate(dot, 0.5, scale=2))

def follow(event, xy):
    if xy is not None:
        dot.x, dot.y = xy

scene.pointer = follow
```

Key bindings use pygame key names and receive no arguments. Pointer callbacks
receive a pygame mouse motion, button-down or button-up event and mapped
coordinates. For manual conversion use `from lume_core.render import fit, to_canvas`.
`fit(canvas, window)` returns the viewport rectangle. For example,
`to_canvas((400, 300), (1280, 720), (800, 600))` returns `(640.0, 360.0)`.

## Running and extending

`run(scene, size=(1280, 720), title="Lume", backend="auto", after_draw=None,
fixed_dt=None, fullscreen=False, window_size=None)` owns pygame display
and font initialization, the event loop and pygame shutdown. Call it on
the main thread. The function blocks until quit or Esc. F11 switches
display mode. The optional window_size sets the initial window dimensions.
Choose auto, cpu or gl. A positive fixed_dt advances a fixed number of
seconds per iteration without the normal clock limit. The optional
after_draw(renderer) hook runs before display flip. Renderer objects are
internal and may change between frames.

For `Layer`, provide two functions. The software function takes a canvas
surface and the node. The OpenGL factory takes a ModernGL context and returns
a function taking the node and logical canvas size. Each callback handles
its own coordinates, scale and opacity. The GL viewport is already set.
Restore any changed framebuffer, viewport or other graphics state before
returning. Create GL resources in the factory and keep them local to the
returned function. Keep persistent model data on the node. A layer removed
across a draw, or a recreated window, can trigger a new factory call.
Do not retain old context objects after shutdown. Register layers before
calling run to include their setup in automatic fallback.
