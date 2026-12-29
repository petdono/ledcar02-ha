"""Compact LEDCAR-02 mode IDs. Reference: LED_UNION/docs/protocol/dmx_model.tsv."""


def _catalog():
    # Preserve the original display names used by existing HA automations.
    effects = {
        "Solid": None, "Dream forward": 1, "Dream reverse": 2,
        "Rainbow flow": 3, "Rainbow reverse": 4, "Rainbow comet": 23,
        "Rainbow chase": 39, "Rainbow fade": 81, "Auto": 255,
    }
    colors = ("red", "green", "blue", "yellow", "cyan", "violet", "white")
    palettes = ("rainbow", "RGB", "yellow/cyan/violet")

    def group(start, family, labels, directions=("",)):
        number = start
        for label in labels:
            for direction in directions:
                if number not in effects.values():
                    title = " ".join((family, label, direction)).strip()
                    effects[f"{number:03} · {title}"] = number
                number += 1

    def pair(start, family, labels):
        group(start, family, labels, ("forward", "reverse"))

    pair(5, "Flow", palettes[1:])
    pair(9, "Six colors", ("red", "green", "blue", "cyan", "yellow", "violet", "white"))
    pair(23, "Comet", ("rainbow", *colors))
    pair(39, "Chase", (*palettes, "red/green", "green/blue", "yellow/blue",
                       "yellow/cyan", "cyan/violet", "black/white"))
    group(57, "Curtain", palettes, ("open", "close"))
    pair(63, "Spotlight", palettes)
    pair(69, "Flutter", palettes)
    group(75, "Hop", ("rainbow", "RGB", "alternate"))
    group(78, "Strobe", palettes)
    group(81, "Fade", ("rainbow", "red mix", "red/violet", "green/cyan",
                       "green/yellow", "blue/violet"))
    group(87, "Curtain close", colors)
    group(94, "Curtain open", colors)
    group(101, "Race", colors)
    pair(108, "Run", (*colors, *palettes))
    group(128, "Run", ("blue/yellow/violet forward", "green/blue/yellow forward",
                       "blue/yellow/violet reverse"))
    pair(131, "Run", ("red on white", "green on red", "blue on green",
                      "yellow on blue", "cyan on yellow", "violet on cyan",
                      "white on violet", "white on red"))
    pair(147, "Run", [f"rainbow on {c}" for c in colors])
    pair(161, "Flow", [f"white/{c}/white" for c in colors[:-1]])
    pair(173, "Flow", [f"{c}/white/{c}" for c in colors[:-1]])
    pair(185, "Run", ("green on blue", "green on red", "red on blue",
                      "cyan on yellow", "yellow on violet", "white on yellow",
                      "yellow on white"))
    pair(199, "Wipe", palettes)
    group(205, "Curtain wipe", palettes, ("open", "close"))
    return effects


EFFECTS = _catalog()
