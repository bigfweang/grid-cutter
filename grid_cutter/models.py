from dataclasses import dataclass


@dataclass(frozen=True)
class Box:
    x: int
    y: int
    w: int
    h: int
    row: int | None = None
    col: int | None = None
    score: float = 1.0
    border_width: int = 0
    content_x: int | None = None
    content_y: int | None = None
    content_w: int | None = None
    content_h: int | None = None

    @property
    def x2(self) -> int:
        return self.x + self.w

    @property
    def y2(self) -> int:
        return self.y + self.h

    @property
    def content_box(self) -> "Box":
        if (
            self.content_x is None
            or self.content_y is None
            or self.content_w is None
            or self.content_h is None
        ):
            return self
        return Box(
            x=self.content_x,
            y=self.content_y,
            w=self.content_w,
            h=self.content_h,
            row=self.row,
            col=self.col,
            score=self.score,
            border_width=self.border_width,
            content_x=self.content_x,
            content_y=self.content_y,
            content_w=self.content_w,
            content_h=self.content_h,
        )
