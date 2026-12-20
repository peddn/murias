"""
Vorkommen: Rohstoffe im Raum, die eine Gilde sammelt (Holz, Erz, Kräuter,
Gemüse).

Ein Vorkommen ist ein Ding mit Prototyp. Es hat eine **Art** (`kind`, ein
Schlüssel von `world.vorkommen.ARTEN`) und nennt die **Gilden**, die es
sehen und sammeln dürfen (`guilds`). Gesammelt wird mit dem Verb einer
Gilde (`hacke`, `schürfe`, `pflücke`, `ernte`); dabei entsteht ein Stück
nach dem Prototyp in `yields`, und das Vorkommen verschwindet. Neue
wachsen über die Bestände im Revier nach (`world/bestaende.py`).

Im Raum steht ein Vorkommen nicht unter „Du siehst“; der Raum fasst die
Vorkommen je Art zu Sätzen zusammen (`deposit_sentences`).

"""

from evennia.objects.objects import DefaultObject
from evennia.typeclasses.attributes import AttributeProperty

from world import vorkommen

from .objects import ObjectParent


class Deposit(ObjectParent, DefaultObject):
    """
    Ein Vorkommen.

    Attribute:
        kind (str): Die Art, ein Schlüssel von `world.vorkommen.ARTEN`.
        guilds (list): Die Gilden, die es sehen und sammeln dürfen,
            Schlüssel von `regeln.GUILDS`.
        yields (str): Der Prototyp des Stücks, das beim Sammeln entsteht.
        amount (int): Wie viele Stücke es hergibt.

    Ein Vorkommen ohne Gilden ist **frei** (Beerenbusch, Pilze): Jeder
    sieht es und sammelt es mit `sammle`, ohne Probe und ohne Werkzeug.

    """

    kind = AttributeProperty("")
    guilds = AttributeProperty([])
    yields = AttributeProperty("")
    amount = AttributeProperty(1)

    @property
    def is_free(self):
        """Ob es keiner Gilde gehört und jeder es sammeln darf."""
        return not self.guilds

    def at_object_creation(self):
        """
        Sehen und finden dürfen es nur Mitglieder seiner Gilden (die
        Sperrfunktion `guild_member` in `server/conf/lockfuncs.py` liest
        dafür `guilds`); mitnehmen kann es niemand.
        """
        super().at_object_creation()
        self.locks.add("view:guild_member();search:guild_member();get:false()")


def deposit_sentences(room, looker):
    """
    Die Sätze, mit denen ein Raum seine Vorkommen zeigt.

    Args:
        room (Object): Der Raum.
        looker (Object): Wer hinsieht.

    Returns:
        list: Die Sätze, je Art erst für Kenner, dann der nichtssagende.

    """
    entries = [
        (obj.kind, obj.access(looker, "view"), obj.key)
        for obj in room.contents
        if isinstance(obj, Deposit)
    ]
    return vorkommen.sentences(vorkommen.group_by_kind(entries))
