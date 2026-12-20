"""
Bestände in der Wildnis von Nereid: was dort von selbst wächst und nachwächst.

Jeder Eintrag sagt, was (ein Prototyp aus `world/prototypes.py`), wo (ein
Biom oder eine Region der Karte, mit ihrem `key` aus `biomes.py`), wie
viele es sein sollen und nach wie vielen Sekunden ein verschwundenes
ersetzt wird. Der Verwalter der Bestände (`world/bestaende.py`) hält die
Zahl; gesetzt wird auf ein zufälliges Feld, auf dem gerade kein Spieler
steht. Nach einer Änderung hier: `evennia reload`.

Die Zahlen sind Vorlagen: etwa ein Beerenbusch je 15 Felder Wiese, eine
Stelle mit Pilzen je 8 Felder Wald und ein Kobold je 12 Felder Wald; der
Besitzer stellt sie nach.

"""

from world.bestaende import wild_stock

RULES = [
    wild_stock("beeren", "BEERENBUSCH", "nereid", count=30, delay=600, biome="grass"),
    wild_stock("pilze", "PILZE", "nereid", count=15, delay=600, biome="forest"),
    # schwache Kobolde im Wald; sie tragen etwas Lapis (`typeclasses/mobs.py`)
    wild_stock("kobolde", "KOBOLD", "nereid", count=10, delay=300, biome="forest"),
]
