from lume_core import Rect, Scene, Text, run

scene = Scene(background="#081326")
scene.add(Text("A change of perspective", 80, 175, 58))
bar = scene.add(Rect(80, 300, 200, 18, "#73D5FF", radius=9))
scene.add(Text("Right to advance   /   Left to return", 80, 530, 26))

scene.bind("right", lambda: scene.animate(bar, 1.2, x=900, y=420))
scene.bind("left", lambda: scene.animate(bar, 1.2, x=80, y=300))
run(scene, title="Lume Core")
