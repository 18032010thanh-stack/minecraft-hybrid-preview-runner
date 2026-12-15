"""Animation metadata independent of Blender; explicit Minecraft tick time."""
from dataclasses import dataclass
from .errors import AssetError


@dataclass(frozen=True)
class TextureAnimation:
    image_width: int
    image_height: int
    frame_width: int
    frame_height: int
    frames: tuple
    interpolate: bool = False

    @classmethod
    def parse(cls, metadata, width, height):
        anim = metadata.get("animation", {})
        if not isinstance(anim, dict):
            raise AssetError("animation metadata must be an object")
        fw, fh = anim.get("width"), anim.get("height")
        if fw is None and fh is None:
            fw = fh = min(width, height)
        else:
            fw, fh = width if fw is None else fw, height if fh is None else fh
        if type(fw) is not int or type(fh) is not int or fw < 1 or fh < 1 or width % fw or height % fh:
            raise AssetError("Invalid animated texture frame dimensions")
        count = (width // fw) * (height // fh)
        default_time = anim.get("frametime", 1)
        if type(default_time) is not int or default_time < 1:
            raise AssetError("Animation frametime must be positive ticks")
        values = anim.get("frames", list(range(count)))
        if not isinstance(values, list) or not values:
            raise AssetError("Animation frames must be a nonempty array")
        frames = []
        for value in values:
            if type(value) is int:
                index, duration = value, default_time
            elif isinstance(value, dict):
                index, duration = value.get("index"), value.get("time", default_time)
            else:
                raise AssetError("Invalid animation frame")
            if type(index) is not int or not 0 <= index < count or type(duration) is not int or duration < 1:
                raise AssetError("Invalid animation index/time")
            frames.append((index, duration))
        return cls(width, height, fw, fh, tuple(frames), bool(anim.get("interpolate", False)))

    def at_tick(self, tick):
        cycle = sum(duration for _, duration in self.frames)
        tick = tick % cycle
        cursor = 0
        for i, (index, duration) in enumerate(self.frames):
            if tick < cursor + duration:
                return index, self.frames[(i + 1) % len(self.frames)][0], (tick - cursor) / duration
            cursor += duration
        raise AssertionError("Animation frame lookup failed")

    def uv_transform(self, index):
        cols = self.image_width // self.frame_width
        sx, sy = self.frame_width / self.image_width, self.frame_height / self.image_height
        return (sx, sy, 1), ((index % cols) * sx, 1 - (index // cols + 1) * sy, 0)
