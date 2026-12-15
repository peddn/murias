"""
Geld: ein Haufen Münzen als ein einziges Ding mit einem Betrag.

„300 Lapis“ sind ein Ding, nicht dreihundert. Kommt ein Haufen an einen
Ort, an dem schon einer derselben Währung liegt (in einem Inventar, am
Boden, in einer Leiche), verschmelzen beide. Geteilt wird mit einer Zahl:
`nimm 50 lapis`, `leg 50 lapis`, `gib wirt 250 lapis`; die Befehle des
Contribs `german` rufen dafür `split_off`.

Die Währung ist der Name des Dings im Prototyp (`LAPIS` in
`world/prototypes.py`); größere Münzen gibt es nicht.

"""

from evennia.typeclasses.attributes import AttributeProperty
from evennia.utils import create

from .objects import Object


class Money(Object):
    """
    Ein Haufen Münzen.

    Attribute:
        amount (int): Der Betrag.

    """

    amount = AttributeProperty(1)

    def get_numbered_name(self, count, looker, **kwargs):
        """
        Evennia ruft das für den Namen in Listen und Meldungen. Ein Haufen
        nennt seinen Betrag statt eines Artikels: "300 Lapis", in jedem Fall
        gleich. Eine einzelne Münze heißt wie jedes Ding ("einen Lapis").

        Args:
            count (int): Wie viele gleiche Dinge gemeint sind.
            looker (Object): Für wen der Name ist.
            **kwargs: Was das Contrib `german` sonst mitgibt; mit
                `return_string` kommt nur ein Text zurück.

        Returns:
            str or tuple: Der Name, oder Einzahl und Mehrzahl.

        """
        if self.amount == 1:
            return super().get_numbered_name(count, looker, **kwargs)
        text = f"{self.amount} {self.plural or self.key}"
        return text if kwargs.get("return_string") else (text, text)

    def split_off(self, number):
        """
        Trennt einen Teil ab. Die Befehle `nimm`, `leg` und `gib` rufen das,
        wenn der Spieler eine Zahl nennt.

        Args:
            number (int): Wie viel.

        Returns:
            Money or None: Ein Haufen mit genau diesem Betrag: dieser selbst,
            wenn es alles ist, sonst ein neuer am selben Ort. None, wenn so
            viel nicht da ist.

        """
        if number < 1 or number > self.amount:
            return None
        if number == self.amount:
            return self
        self.amount -= number
        return create_money(number, self.location, like=self)

    def at_post_move(self, source_location, move_type="move", **kwargs):
        """
        Evennia ruft das nach jeder Bewegung. Liegt am neuen Ort schon Geld
        derselben Währung, nimmt dieser Haufen es in sich auf.

        Args:
            source_location (Object): Woher der Haufen kommt.
            move_type (str): Die Art der Bewegung.
            **kwargs: Was Evennia durchreicht.

        """
        super().at_post_move(source_location, move_type=move_type, **kwargs)
        self.merge()

    def merge(self):
        """Nimmt alles Geld derselben Währung am selben Ort in sich auf."""
        if not self.location:
            return
        for other in list(self.location.contents):
            if other is not self and isinstance(other, Money) and other.key == self.key:
                self.amount += other.amount
                other.delete()


def create_money(amount, location, like=None, prototype="LAPIS"):
    """
    Legt Geld an einen Ort; liegt dort schon welches, wird es mehr.

    Args:
        amount (int): Der Betrag.
        location (Object): Wohin: ein Raum, eine Figur, eine Leiche.
        like (Money, optional): Ein Haufen, dessen Währung der neue hat.
            Er selbst verschmilzt nicht mit dem neuen (so teilt
            `split_off`).
        prototype (str, optional): Der Prototyp der Währung, wenn `like`
            fehlt.

    Returns:
        Money: Der Haufen am Ort, mit dem neuen Betrag darin.

    """
    if like is not None:
        # ohne die Haken der Bewegung an den Ort, sonst verschmölze der
        # Teil gleich wieder mit dem Haufen, von dem er kommt
        pile = create.create_object(type(like), key=like.key)
        pile.set_grammar(
            gender=like.gender,
            plural=like.plural,
            adjective=like.adjective,
            oblique=like.oblique,
            genitive=like.genitive,
        )
        pile.db.desc = like.db.desc
        pile.amount = amount
        pile.location = location
        return pile
    from evennia.prototypes.spawner import spawn

    pile = spawn(prototype)[0]
    pile.amount = amount
    pile.location = location
    pile.merge()
    return pile


def money_of(holder, key="Lapis"):
    """
    Zählt das Geld, das jemand bei sich hat.

    Args:
        holder (Object): Wer oder was es hält.
        key (str, optional): Der Name der Währung.

    Returns:
        int: Der Betrag.

    """
    return sum(obj.amount for obj in holder.contents if isinstance(obj, Money) and obj.key == key)
