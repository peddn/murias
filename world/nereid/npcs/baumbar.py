"""
NPCs der Baumbar.

Der Wirt ist ein Gerüst: Auslöser, Texte, Angebot und Preise sind einfache,
sachliche Vorlagen; der Besitzer überschreibt sie. Wie Auslöser und
Abläufe geschrieben werden, steht in `world/npcs.py`, wie ein Angebot, in
`world/handel.py`.

"""

from typeclasses.npcs import Merchant
from world import regeln
from world.handel import ware
from world.npcs import angesprochen, betritt, sagt


class Wirt(Merchant):
    """Der Wirt der Baumbar: verkauft einfache Speisen und Getränke."""

    grammar = {"gender": "m", "plural": "Wirte"}
    desc = "Der Wirt der Baumbar."
    # Köche sehen genau, was er beim Kochen tut
    guild = regeln.COOKS
    # Ware, Preis und wie er sie macht: den Eintopf nach dem Rezept der
    # Köche, das andere holt er hervor. Eigene Schritte: siehe
    # `world/handel.py`.
    wares = [
        ware("GETRAENK", 30),
        ware("NAHRUNG", 50),
        ware("GEMUESEEINTOPF", 200, rezept="gemüseeintopf"),
    ]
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
