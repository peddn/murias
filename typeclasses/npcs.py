"""
NPCs: Personen, die nicht von Spielern gesteuert werden, mit denen man
spricht und die auf das reagieren, was um sie geschieht.

Ein NPC steht auf demselben Unterbau wie ein Gegner (`typeclasses/mobs.py`):
Er hat Werte, kann Ausrüstung tragen und kämpfen. Er ist aber friedlich
und lässt sich nicht angreifen, bis ein Ablauf ihn umschaltet oder seine
Klasse es erlaubt.

Was ein NPC tut, steht in seinen **Auslösern** (`triggers`); wie man sie
schreibt, steht in `world/npcs.py`. Ein eigener NPC ist eine Unterklasse
von `Npc`, etwa in `world/nereid/npcs/`, mit einem Prototyp in
`world/prototypes.py`.

"""

from world import npcs

from .mobs import Mob


class Npc(Mob):
    """
    Ein NPC.

    Unterklassen setzen zusätzlich zu den Vorgaben eines Gegners (Grammatik,
    Werte, Ausrüstung):

    Attribute:
        desc (str): Die Beschreibung bei `schau`. Eine, die ein Builder dem
            einzelnen NPC gegeben hat, geht vor.
        ambient (tuple): Sätze, die der NPC ab und zu von selbst zeigt, mit
            den Platzhaltern der Raummeldungen (`{Wer}`, `{wen}` …).
        triggers (tuple): Die Auslöser, siehe `world/npcs.py`.
        attackable (bool): Ob Spieler ihn von sich aus angreifen dürfen.

    """

    kind = "humanoid"
    desc = ""
    ambient = ()
    triggers = ()
    attackable = False

    def at_object_creation(self):
        """
        Ein NPC lässt sich nur angreifen, wenn seine Klasse es erlaubt. Seine
        Grammatik gilt ganz, auch ein Eigenschaftswort (bei Gegnern lost die
        Variante es aus).
        """
        super().at_object_creation()
        self.set_grammar(**self.grammar)
        if not self.attackable:
            self.locks.add("attack:false()")

    def texts(self):
        """
        Beschreibung und Raummeldungen stehen beim NPC in seiner Klasse,
        nicht in `world/gegnertexte.py`.

        Returns:
            dict: `desc` (str) und `ambient` (list).

        """
        return {"desc": self.desc, "ambient": list(self.ambient)}

    def react(self, event, actor=None, words=(), later=False):
        """
        Lässt den NPC auf ein Ereignis reagieren, wenn er einen Auslöser
        dafür hat. Auf andere NPCs und Gegner reagiert er nicht. Läuft
        schon ein Ablauf, verfällt das Ereignis; nur ein Angriff
        unterbricht.

        Args:
            event (str): Das Ereignis, eine der Konstanten in
                `world/npcs.py`.
            actor (Object, optional): Wer es ausgelöst hat.
            words (iterable, optional): Die Wörter des Gesagten oder die
                Namen der Prototypen des gegebenen Dings.
            later (bool, optional): Erst reagieren, wenn der Befehl, der
                das Ereignis ausgelöst hat, seine Meldungen gezeigt hat.

        Returns:
            bool: Ob ein Ablauf begonnen hat.

        """
        if not self.pk or getattr(actor, "is_mob", False):
            return False
        trigger = npcs.matching(self.triggers, event, words)
        if not trigger:
            return False
        if running := self.ndb.routine:
            if event != npcs.ATTACKED:
                return False
            running.stop()
        steps = (npcs.pause(0), *trigger.steps) if later else trigger.steps
        npcs.Routine(self, steps, actor).start()
        return True

    def at_heard(self, speaker, text, addressed=False):
        """
        `Character.at_say` ruft das für alles, was im Raum gesagt wird.
        Wer angesprochen ist, sieht erst bei den Auslösern dafür nach und
        hört sonst wie alle anderen.

        Args:
            speaker (Object): Wer spricht.
            text (str): Was er sagt.
            addressed (bool, optional): Ob der NPC angesprochen ist.

        """
        words = npcs.words_of(text)
        if addressed and self.react(npcs.ADDRESSED, speaker, words):
            return
        self.react(npcs.SAID, speaker, words)

    def at_object_receive(self, moved_obj, source_location, move_type="move", **kwargs):
        """
        Evennia ruft das, wenn der NPC etwas bekommt. Gibt es ihm jemand,
        kann ein Auslöser greifen; Stichwörter sind dabei die Prototypen
        des Dings.

        Args:
            moved_obj (Object): Das Ding.
            source_location (Object): Woher es kommt.
            move_type (str): Die Art der Bewegung.
            **kwargs: Was Evennia durchreicht.

        """
        super().at_object_receive(moved_obj, source_location, move_type=move_type, **kwargs)
        if move_type == "give":
            keys = moved_obj.tags.get(category="from_prototype", return_list=True)
            # `gib` meldet die Gabe erst nach diesem Aufruf
            self.react(npcs.RECEIVES, source_location, keys, later=True)
