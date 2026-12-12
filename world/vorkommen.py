"""
Arten der Vorkommen und die Sätze, mit denen ein Raum sie zeigt.

Ein Vorkommen (`typeclasses/deposits.py`) hat eine **Art**. Der Raum fasst
seine Vorkommen je Art zu Sätzen zusammen, je nach Betrachter:

- Wer ein Vorkommen erkennt (in einer der Gilden ist, die es nennt), liest
  den Satz für Kenner (`known`); darin steht `{liste}` für die Namen der
  erkannten Vorkommen, mit „und“ aufgezählt.
- Wer ein Vorkommen dieser Art nicht erkennt, liest den nichtssagenden
  Satz (`unknown`). Beide Sätze dürfen nebeneinander stehen.

Die Sätze schreibt der Besitzer; die Einträge hier sind Platzhalter. Eine
neue Art: ein Eintrag in ARTEN, dann im Prototyp des Vorkommens `kind` auf
ihren Schlüssel setzen.

"""

from evennia.utils.utils import iter_to_str

ARTEN = {
    "holz": {"known": "(Satz für Kenner fehlt: {liste}.)", "unknown": "(Satz für Fremde fehlt.)"},
    "erz": {"known": "(Satz für Kenner fehlt: {liste}.)", "unknown": "(Satz für Fremde fehlt.)"},
    "kraut": {"known": "(Satz für Kenner fehlt: {liste}.)", "unknown": "(Satz für Fremde fehlt.)"},
    "gemuese": {
        "known": "(Satz für Kenner fehlt: {liste}.)",
        "unknown": "(Satz für Fremde fehlt.)",
    },
}


def group_by_kind(entries):
    """
    Ordnet die Vorkommen eines Raums nach ihrer Art.

    Args:
        entries (list): Je Vorkommen `(art, erkannt, name)`: der Schlüssel
            seiner Art, ob der Betrachter es erkennt, und sein Name.

    Returns:
        list: Je Art `(art, namen, unerkannt)`, in der Reihenfolge, in der
        die Arten zuerst vorkommen: die Namen der erkannten Vorkommen (jeder
        einmal, in ihrer Reihenfolge) und ob mindestens eines nicht erkannt
        wurde.

    """
    groups = {}
    for kind, known, name in entries:
        names, unknown = groups.get(kind, ([], False))
        if known and name not in names:
            names.append(name)
        groups[kind] = (names, unknown or not known)
    return [(kind, names, unknown) for kind, (names, unknown) in groups.items()]


def sentences(groups, kinds=None):
    """
    Macht aus den Gruppen von `group_by_kind` die Sätze für den Raum.

    Args:
        groups (list): Je Art `(art, namen, unerkannt)`.
        kinds (dict, optional): Die Arten mit ihren Sätzen; sonst ARTEN.

    Returns:
        list: Die Sätze: je Art erst der für Kenner, wenn etwas erkannt
        wurde, dann der nichtssagende, wenn etwas nicht erkannt wurde. Eine
        Art ohne Eintrag ergibt einen Hinweis für den Builder, der keinen
        Namen verrät.

    """
    kinds = ARTEN if kinds is None else kinds
    found = []
    for kind, names, unknown in groups:
        texts = kinds.get(kind)
        if not texts:
            found.append(f"(Art „{kind}“ fehlt in world/vorkommen.py.)")
            continue
        if names:
            found.append(texts["known"].format(liste=iter_to_str(names, endsep=" und")))
        if unknown:
            found.append(texts["unknown"])
    return found
