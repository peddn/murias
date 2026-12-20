"""
Quests der Baumbar.

Titel, Texte und Lohn sind einfache, sachliche Vorlagen; der Besitzer
überschreibt sie. Wie eine Quest beschrieben wird, steht in
`world/quests.py`.

"""

from world.quests import defeat, quest

# Der Auftrag des Wirts Naldor: die Riesenspinne unter dem Keller besiegen.
# Angenommen und abgeschlossen wird bei ihm (`world/nereid/npcs/baumbar.py`).
KELLER = quest(
    "keller",
    title="Schädlinge im Keller",
    goal=defeat("RIESENSPINNE"),
    xp=50,
    lapis=300,
    items=["BALSAMICO"],
    texts={
        "accepted": "Besiege die Riesenspinne unter dem Keller der Baumbar.",
        "done": "Die Riesenspinne ist besiegt. Sprich mit Naldor über den Keller.",
    },
)
