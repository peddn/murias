"""
Räume mit eigenem Verhalten in Nereid, eine Datei je Ort.

Hier stehen Raumklassen für Räume, die mehr können als die anderen: einen
Befehl nur in diesem Raum, eine Reaktion auf etwas, ein Rätsel. Jede ist
eine Unterklasse von `PlaceRoom` (`world/wildlands/places.py`) und erbt
damit alles, was die Räume der Karten schon können (Beschreibung,
Einzelheiten, Raummeldungen, Revier, feste Dinge, Reset).

Jeder Ort bekommt eine eigene Datei in diesem Ordner, etwa `baumbar.py`
für die Baumbar. Eine neue Datei findet der Karteneditor von selbst; sie
muss nirgends eingetragen werden. Im Editor wählst du die Klasse am Raum
unter „Verhalten“; dort steht jede Raumklasse aus diesem Ordner mit der
ersten Zeile ihrer Beschreibung. Danach „Ins Spiel bringen“.

Achtung: Der Name einer Klasse darf nicht mit _ beginnen oder enden.
Evennia legt für jede Klasse ein Datenbankmodell an, und Django lehnt
solche Namen ab; der Server startet dann nicht.

Ein weiterer Ordner dieser Art kommt in `BEHAVIOR_PACKAGES` in
`world/karten.py`.

"""
