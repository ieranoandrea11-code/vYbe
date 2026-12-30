"""Pelli visive. Lo stile cambia i colori, non mette in play niente."""

from __future__ import annotations

from dataclasses import dataclass


CREAM = "#f4efe6"
MUTED = "#b3a89c"
BRASS = "#e4c07a"
HOME_INK = "#100e0c"
HOME_RAISED = "#1c1815"
HOME_LINE = "#3a322b"


@dataclass(frozen=True)
class Style:
    key: str
    name: str
    line: str
    colors: tuple[str, str, str]
    accent: str
    ink: str


STYLES: dict[str, Style] = {
    "jazz": Style(
        "jazz",
        "Jazz club",
        "ottone, fumo, notte",
        ("#24160f", "#5c3d28", "#8a6840"),
        "#e4c07a",
        "#14100c",
    ),
    "soul": Style(
        "soul",
        "Soul",
        "ambra e voce vicina",
        ("#2a140f", "#6a3828", "#a86448"),
        "#f0a36b",
        "#160e0c",
    ),
    "elettronica": Style(
        "elettronica",
        "Elettronica",
        "neon tenuto basso",
        ("#141022", "#2e2660", "#1d6d62"),
        "#8ef6d3",
        "#0c0b14",
    ),
    "classica": Style(
        "classica",
        "Classica",
        "carta, oro, silenzio",
        ("#1a1814", "#4a4338", "#8a7b62"),
        "#e6d3a1",
        "#12110e",
    ),
    "hiphop": Style(
        "hiphop",
        "Hip hop",
        "contrasto secco",
        ("#161616", "#3a241c", "#6a3024"),
        "#ff5a36",
        "#101010",
    ),
    "indie": Style(
        "indie",
        "Indie",
        "polvere e rosa",
        ("#24181c", "#5a3944", "#8a5c68"),
        "#f0a3b5",
        "#161214",
    ),
    "rock": Style(
        "rock",
        "Rock",
        "rosso di palco",
        ("#1c1010", "#5a2424", "#8a3834"),
        "#ff6b6b",
        "#140c0c",
    ),
    "ambient": Style(
        "ambient",
        "Ambient",
        "nebbia e vetro",
        ("#12181c", "#2a3c44", "#4e6870"),
        "#9fd0de",
        "#0e1214",
    ),
    "pop": Style(
        "pop",
        "Pop",
        "luce diretta",
        ("#241018", "#5c2844", "#8a4068"),
        "#ff7ab8",
        "#140c12",
    ),
    "folk": Style(
        "folk",
        "Folk",
        "legno e voce",
        ("#1c160f", "#4e3c24", "#7a6238"),
        "#d7b56d",
        "#14110c",
    ),
}

ORDER: list[str] = [
    "jazz",
    "soul",
    "elettronica",
    "folk",
    "rock",
    "classica",
    "hiphop",
    "indie",
    "pop",
    "ambient",
]

KIND_LABEL = {
    "canzone": "Canzone",
    "album": "Album",
    "artista": "Artista",
}

MOODS = [
    "notte",
    "viaggio",
    "concentrazione",
    "malinconia",
    "festa",
    "pioggia",
    "estate",
    "intimità",
    "mattina",
    "città",
]

GENRES = [
    "jazz",
    "soul",
    "elettronica",
    "rock",
    "folk",
    "pop",
    "classica",
    "hip hop",
    "r&b",
    "ambient",
]


def get_style(key: str | None) -> Style:
    if key and key in STYLES:
        return STYLES[key]
    return STYLES["jazz"]
