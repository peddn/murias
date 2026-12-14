"""
NPCs der Baumbar.

Der Wirt ist ein Gerüst: Auslöser und Texte sind einfache, sachliche
Vorlagen; der Besitzer überschreibt sie. Wie Auslöser und Abläufe
geschrieben werden, steht in `world/npcs.py`.

"""

from typeclasses.npcs import Npc
from world.npcs import angesprochen, betritt, sagt


class Wirt(Npc):
    """Der Wirt der Baumbar."""

    grammar = {"gender": "m", "plural": "Wirte"}
    desc = "Der Wirt der Baumbar."
    triggers = [
        betritt(ablauf=[sagt("Willkommen in der Baumbar.")]),
        angesprochen(
            "keller",
            "problem",
            "schädlinge",
            ablauf=[sagt("Im Keller unter der Baumbar machen sich Schädlinge breit.")],
        ),
        angesprochen(ablauf=[sagt("Dazu weiß ich nichts.")]),
    ]
