"""LEDCAR-02 compact frames. See LycheeAPPF/led-ble-car PROTOCOL.md §§4, 7b."""
from .effects import EFFECTS

SERVICE = "0000ffe0-0000-1000-8000-00805f9b34fb"
CHAR = "0000ffe1-0000-1000-8000-00805f9b34fb"


def frame(op, *args, strand=1):
    if strand not in (1, 2):
        raise ValueError("Select LED 1 or LED 2")
    return bytes([0x7B, op, *args, *([0xFF] * (5 - len(args))), strand, 0xBF])


def speed(value, strand):
    if not 0 <= value <= 100:
        raise ValueError("Speed outside 0..100")
    return frame(2, int(value), 0, strand=strand)


def commands(on, rgb=None, brightness=None, effect=None, *, strand=1, wake=True):
    if not on or brightness == 0:
        return [frame(1, 0, 0, strand=strand)]
    frames = [frame(4, 1, strand=strand)] if wake else []
    if effect and effect != "Solid":
        frames.append(frame(3, EFFECTS[effect], strand=strand))
    elif rgb is not None:
        frames.append(frame(7, *rgb, 0, strand=strand))
    if brightness is not None:
        if not 1 <= brightness <= 255:
            raise ValueError("Brightness outside 1..255")
        frames.append(frame(1, max(1, round(brightness * 100 / 255)), 0, strand=strand))
    return frames
