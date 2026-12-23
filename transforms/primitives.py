"""从随题 PNG 的 RGB 像素提取图元；不读取同目录的任何其他文件。"""

from dataclasses import dataclass
from pathlib import Path
import struct
import zlib


@dataclass(frozen=True)
class Point:
    hour: int
    offset_px: int  # 距最下方刻度线，向上为正
    style: str      # solid 或 hollow；没有点的时刻不在 points 中


@dataclass(frozen=True)
class Panel:
    strategy: str
    meter_id: str
    origin: int
    px_per_tick: int
    points: tuple[Point, ...]


# 试卷绘图格式：每个标题、刻度字符由 7 行、每行 5 位的可见字形组成。
_FONT = {
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 6, 8, 16, 31),
    "3": (30, 1, 1, 14, 1, 1, 30),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 12),
    "-": (0, 0, 0, 31, 0, 0, 0),
    ":": (0, 4, 4, 0, 4, 4, 0),
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (28, 18, 17, 17, 17, 18, 28),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 14),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 17, 25, 21, 19, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 21, 10),
    "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    " ": (0,) * 7,
}
_GLYPHS = {v: k for k, v in _FONT.items()}
_CELL_WIDTH, _CELL_HEIGHT = 512, 396
_INK = bytes.fromhex("162f49")
_TICK = bytes.fromhex("60788d")
_SOLID = (bytes.fromhex("2358c4"), bytes.fromhex("007b73"))
_RING = bytes.fromhex("c05016")
_WHITE = b"\xff\xff\xff"


def _decode(data: bytes) -> tuple[int, int, bytes]:
    """只支持随题的三块、非交错、无行过滤的 RGB8 格式。"""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("PNG 签名错误")
    offset = 8
    blocks = {}
    for tag in (b"IHDR", b"IDAT", b"IEND"):
        size = int.from_bytes(data[offset:offset + 4], "big")
        end = offset + 8 + size
        if end + 4 > len(data) or data[offset + 4:offset + 8] != tag:
            raise ValueError("PNG 分块不完整")
        if zlib.crc32(data[offset + 4:end]) != int.from_bytes(data[end:end + 4], "big"):
            raise ValueError("PNG 校验失败")
        blocks[tag] = data[offset + 8:end]
        offset = end + 4
    header = blocks[b"IHDR"]
    if header[8:] != b"\x08\x02\0\0\0" or blocks[b"IEND"] or offset != len(data):
        raise ValueError("不支持该 PNG 编码")
    width, height = struct.unpack(">II", header[:8])
    if width != 2 * _CELL_WIDTH or height not in (2 * _CELL_HEIGHT, 3 * _CELL_HEIGHT):
        raise ValueError("不支持该图版尺寸")
    stride = width * 3 + 1
    inflater = zlib.decompressobj()
    raw = inflater.decompress(blocks[b"IDAT"], height * stride + 1)
    if (not inflater.eof or inflater.unused_data or len(raw) != height * stride
            or any(raw[::stride])):
        raise ValueError("不支持该 PNG 扫描行格式")
    return stride, height, raw


def _panel(pixel) -> Panel | None:
    def text(x: int, y: int, count: int, scale: int, ink: bytes = _INK) -> str:
        chars = []
        for _ in range(count):
            rows = tuple(
                sum(1 << (4 - i) for i in range(5)
                    if pixel(x + i * scale, y + j * scale) == ink)
                for j in range(7)
            )
            if rows not in _GLYPHS:
                raise ValueError("无法识别面板文字")
            chars.append(_GLYPHS[rows])
            x += 6 * scale
        return "".join(chars)

    ticks = [y for y in range(332, 71, -1) if pixel(59, y) == _TICK]
    if not ticks:
        return None
    strategy = text(70, 24, 1, 3, _WHITE)
    meter_id = text(113, 24, 3, 3)
    if not (strategy.isupper() and meter_id.startswith("M") and meter_id[1:].isdigit()):
        raise ValueError("面板标题无效")
    if len(ticks) < 2:
        raise ValueError("刻度不足")
    bottom = ticks[0]
    step = bottom - ticks[1]
    origin = int(text(14, bottom - 7, 3, 2))
    for i, y in enumerate(ticks[1:], 1):
        if bottom - y != i * step or int(text(14, y - 7, 3, 2)) != origin + i:
            raise ValueError("纵轴刻度不连续")
    points = []
    for x in range(108, 469, 120):
        label = text(x - 29, 354, 5, 2)
        if not label.endswith(":00"):
            raise ValueError("无法识别整点时刻")
        hour = int(label[:2])
        hits = []
        for y in ticks:
            color = pixel(x, y)
            if color in _SOLID:
                hits.append(Point(hour, bottom - y, "solid"))
            elif color == _WHITE and pixel(x + 6, y) == pixel(x - 6, y) == _RING:
                hits.append(Point(hour, bottom - y, "hollow"))
        if len(hits) > 1:
            raise ValueError("单个时刻有多个标记")
        points.extend(hits)
    return Panel(strategy, meter_id, origin, step, tuple(points))


def read_panels(image: Path) -> list[Panel]:
    """返回按画面先行后列排列的图元；读图失败抛出 ValueError。"""
    try:
        stride, height, raw = _decode(image.read_bytes())
    except (OSError, zlib.error) as exc:
        raise ValueError("无法读取分表图") from exc

    def pixel(x: int, y: int) -> bytes:
        start = 1 + (y + top) * stride + 3 * (x + left)
        return raw[start:start + 3]

    panels = []
    for top in range(0, height, _CELL_HEIGHT):
        for left in (0, _CELL_WIDTH):
            panel = _panel(pixel)
            if panel is not None:
                panels.append(panel)
    if not panels:
        raise ValueError("无可读面板")
    return panels
