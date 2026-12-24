# Changelog

## 0.5.0rc1

First public release candidate of the Python engine by Francesco Pallotta.

- Persistent scenes, property animation, keyboard and pointer input.
- Text, images, rectangles and programmable graphics layers.
- Resizable and full-screen windows with proportional canvas mapping.
- OpenGL layer cleanup on removal, context recreation and shutdown.

### Migration from private builds

Replace imports such as `from lume import Scene` with
`from lume_core import Scene`. The same applies to `lume_core.render`
and `lume_core.scene`. The package does not provide a `lume` alias.
The private keynote, demonstrations and benchmark data are distributed separately.
