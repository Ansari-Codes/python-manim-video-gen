from manim import *

class Test(Scene):
    def construct(self):
        eq = Tex(r"E = mc^2")
        self.play(Write(eq))
        self.wait()