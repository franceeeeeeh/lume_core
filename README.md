# Lume Core

A Python graphics engine for interactive, real-time presentations.

Keep a chart, a label or a custom visual on screen as the story changes.
Each object lives in a scene. Animate its properties, bind keys to new
targets and let the presenter change direction mid-transition. The next
animation starts from the object's current value.

**0.5.0rc1 is a pre-release.** The API may change before a stable release.
Lume Core is a Python library. There is no standalone player, slide file
format or visual editor in this package.

## Install

Lume Core is available on [PyPI](https://pypi.org/project/lume-core/). Use a fresh virtual environment with Python 3.11 or newer. The distribution name is `lume-core` and the Python import is `lume_core`.

Install the current release candidate:

```bash
python -m pip install lume-core==0.5.0rc1
```

To install from a checkout of the [source repository](https://github.com/franceeeeeeh/lume_core), run `python -m pip install .` from the repository root. Report problems in the [issue tracker](https://github.com/franceeeeeeh/lume_core/issues).

The package installs pygame-ce and ModernGL. Avoid installing classic pygame
in the same environment because both pygame distributions provide the
`pygame` module. The unrelated PyPI project named `lume` is not required.

## Run a first scene

Save the following as `first_scene.py` and run `python first_scene.py`
from a desktop session. Press Right and then Left before the bar arrives.

```python
from lume_core import Rect, Scene, Text, run

scene = Scene(background="#081326")
scene.add(Text("A change of perspective", 80, 175, 58))
bar = scene.add(Rect(80, 300, 200, 18, "#73D5FF", radius=9))
scene.add(Text("Right to advance   /   Left to return", 80, 530, 26))

scene.bind("right", lambda: scene.animate(bar, 1.2, x=900, y=420))
scene.bind("left", lambda: scene.animate(bar, 1.2, x=80, y=300))
run(scene, title="Lume Core")
```

F11 toggles full screen. Esc exits. Start directly in full screen with
`run(scene, fullscreen=True)`. The logical canvas defaults to 1280 × 720.
Resizing preserves its aspect ratio. Pointer callbacks receive canvas
coordinates or `None` outside the canvas.

## Rendering and extensions

- Add `Text`, `Image` and `Rect` nodes in drawing order.
- Animate position, scale, opacity or numeric properties you define.
- Override `Scene.update(dt)` to advance a model in seconds.
- Use `Layer` for procedural graphics with separate OpenGL and software callbacks.

By default Lume Core requests an OpenGL 3.3 core context. If initialization
fails it tries a pygame-ce software surface. Use `backend="gl"` to surface
initialization errors or `backend="cpu"` to force software rendering.
A desktop display is required for normal use. The fallback does not recover
a lost graphics context during rendering. Custom layers determine their
own software appearance. F11 recreates the window and graphics resources.

## Compatibility and testing

Python 3.11 is the minimum declared version. This release is built and
tested with CPython 3.12 on Linux. The OpenGL test environment uses Mesa
llvmpipe, a software renderer. The packaged release has not been verified
on physical GPUs, macOS or Windows. Availability of compatible dependency
wheels and graphics drivers varies by platform. The normal loop targets
60 frames per second. Actual frame rate depends on the workload and system.

The source distribution includes `docs/API.md`, a runnable example and
standard-library tests. From the extracted source directory, install with
`python -m pip install .` and run `python -m unittest discover -s tests -v`.
Set the environment variable `TEST_LUME=gl` to include OpenGL lifecycle tests.

## License

Original Lume Core code is licensed under Apache-2.0. See LICENSE, NOTICE
and THIRD_PARTY_NOTICES.md for attribution and dependency information.
