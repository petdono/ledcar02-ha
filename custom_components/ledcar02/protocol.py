"""LEDCAR-02 compact frames. See LycheeAPPF/led-ble-car PROTOCOL.md §§4, 7b."""
SERVICE = "0000ffe0-0000-1000-8000-00805f9b34fb"
CHAR = "0000ffe1-0000-1000-8000-00805f9b34fb"
EFFECTS = {
    "Solid": None, "Dream forward": 1, "Dream reverse": 2,
    "Rainbow flow": 3, "Rainbow reverse": 4, "Rainbow comet": 23,
    "Rainbow chase": 39, "Rainbow fade": 81,
}


def frame(op, *args):
    return bytes([0x7B, op, *args, *([0xFF] * (6 - len(args))), 0xBF])


def commands(on, rgb=None, brightness=None, effect=None):
    if not on or brightness == 0:
        return [frame(4, 0)]
    frames = [frame(4, 1)]
    if effect and effect != "Solid":
        frames.append(frame(3, EFFECTS[effect]))
    elif rgb is not None:
        frames.append(frame(7, *rgb, 0))
    if brightness is not None:
        if not 1 <= brightness <= 255:
            raise ValueError("Brightness outside 1..255")
        frames.append(frame(1, max(1, round(brightness * 100 / 255)), 0))
    return frames
