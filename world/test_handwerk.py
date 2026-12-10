"""
Tests für das Handwerk: Leichen verwerten, Ausrüstung zerlegen
(`commands/handwerk.py`) und das Handwerk Jagen, das durch Gebrauch wächst.

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from evennia.contrib.base_systems.german.german import named
from evennia.prototypes.spawner import spawn
from evennia.utils.test_resources import EvenniaCommandTest

from commands.default_cmdsets import CharacterCmdSet
from commands.handwerk import CmdVerwerte, CmdZerlege
from commands.kampf import CmdPluendere
from typeclasses.corpse import Corpse
from typeclasses.gear import Gear

from . import regeln
from .testhilfe import NeutralTexts


class TestCrafting(NeutralTexts, EvenniaCommandTest):
    """Läuft mit den Einstellungen des Spiels: `char1` ist eine Figur von murias."""

    def give(self, prototype_key):
        """Erzeugt ein Stück im Besitz von `char1`."""
        item = spawn(prototype_key)[0]
        item.location = self.char1
        return item

    def corpse_of(self, prototype_key):
        """Lässt einen Gegner sterben und liefert seine Leiche."""
        mob = spawn(prototype_key)[0]
        mob.location = self.room1
        with patch("typeclasses.mobs.roll", return_value=100):
            mob.at_defeat(self.char1)
        return [obj for obj in self.room1.contents if isinstance(obj, Corpse)][-1]

    def verwerte(self, rolled, expected=None):
        """
        Verwertet eine frische Rattenleiche mit diesem Wurf und liefert die
        Leiche. Ältere Leichen verschwinden vorher, damit "Leiche" eindeutig
        ist. Ohne `expected` wird die Meldung nicht geprüft.
        """
        for old in [obj for obj in self.room1.contents if isinstance(obj, Corpse)]:
            old.delete()
        corpse = self.corpse_of("RATTE")
        with patch("typeclasses.characters.roll", return_value=rolled):
            if expected is None:
                self.call(CmdVerwerte(), "Leiche")
            else:
                self.call(CmdVerwerte(), "Leiche", expected)
        return corpse

    def names(self):
        """Was `char1` bei sich trägt, mit Artikel, sortiert."""
        return sorted(
            obj.get_numbered_name(1, self.char1, return_string=True) for obj in self.char1.contents
        )

    def test_commands_are_available(self):
        cmdset = CharacterCmdSet()
        cmdset.at_cmdset_creation()
        self.assertIsInstance(cmdset.get("verwerte"), CmdVerwerte)
        self.assertIsInstance(cmdset.get("zerlege"), CmdZerlege)

    # Art und Leiche

    def test_kind_of_mob_and_corpse(self):
        rat, orc = spawn("RATTE")[0], spawn("ORK")[0]
        self.assertTrue(rat.tags.has("tier", category="art"))
        self.assertTrue(orc.tags.has("humanoid", category="art"))
        rat_corpse = self.corpse_of("RATTE")
        self.assertTrue(rat_corpse.tags.has("tier", category="art"))
        self.assertEqual(tuple(rat_corpse.db.harvest), ("RATTENFELL", "abgezogen"))
        orc_corpse = self.corpse_of("ORK")
        self.assertTrue(orc_corpse.tags.has("humanoid", category="art"))
        self.assertIsNone(orc_corpse.db.harvest)

    # verwerte

    def test_what_cannot_be_harvested(self):
        self.call(CmdVerwerte(), "", "Was willst du verwerten?")
        self.call(CmdVerwerte(), "Char2", "Char2 lässt sich nicht verwerten.")
        self.corpse_of("ORK")
        self.call(CmdVerwerte(), "Leiche", "Aus dieser Leiche lässt sich nichts gewinnen.")

    def test_needs_a_knife(self):
        corpse = self.corpse_of("RATTE")
        self.call(CmdVerwerte(), "Leiche", "Dafür brauchst du ein Jagdmesser oder einen Dolch.")
        self.give("KURZSCHWERT")
        self.call(CmdVerwerte(), "Leiche", "Dafür brauchst du ein Jagdmesser oder einen Dolch.")
        # die Leiche ist unberührt, gelernt wurde nichts
        self.assertIsNone(corpse.db.harvested)
        self.assertEqual(self.char1.craft_state("hunting"), (0, 0))

    def test_not_while_fighting(self):
        self.give("DOLCH")
        corpse = self.corpse_of("RATTE")
        rat = spawn("RATTE")[0]
        rat.location = self.room1
        rat.db.combat_target = self.char1
        self.call(CmdVerwerte(), "Leiche", "Mitten im Kampf hast du dafür keine Hand frei.")
        self.assertIsNone(corpse.db.harvested)

    def test_a_beginner_ruins_the_hide_and_learns(self):
        self.give("DOLCH")
        # Jagen 0: Auch eine 5 misslingt. Ein Fehlschlag bringt 1 Erfahrung,
        # das erste Prozent kostet 1.
        corpse = self.verwerte(
            5,
            "Du verwertest die Leiche, aber es gerät dir schlecht: "
            "Du behältst ein zerschnittenes Rattenfell.|Jagen steigt auf 1 %.",
        )
        self.assertEqual(self.char1.craft_state("hunting"), (1, 0))
        self.assertEqual(self.names(), ["ein Dolch", "ein zerschnittenes Rattenfell"])
        hide = [obj for obj in self.char1.contents if obj.key == "Rattenfell"][0]
        self.assertTrue(hide.tags.has("fell", category="crafting_material"))
        # die Leiche ist abgezogen, ein zweites Mal geht nicht
        self.assertEqual(corpse.db.harvested, "abgezogen")
        self.assertEqual(
            corpse.db.desc, "Die übel zugerichtete Leiche einer Ratte. Sie ist abgezogen."
        )
        self.call(CmdVerwerte(), "Leiche", "Die Leiche ist schon abgezogen.")
        self.assertEqual(self.char1.craft_state("hunting"), (1, 0))

    def test_success_and_critical(self):
        self.give("DOLCH")
        self.char1.db.crafts = {"hunting": (50, 0)}
        self.verwerte(40, "Du verwertest die Leiche und gewinnst ein Rattenfell.")
        self.assertEqual(self.char1.craft_state("hunting"), (50, 2))  # 6 für das nächste Prozent
        self.verwerte(44, "Du verwertest die Leiche und gewinnst ein makelloses Rattenfell.")
        self.assertEqual(self.char1.craft_state("hunting"), (50, 5))
        self.assertEqual(self.names(), ["ein Dolch", "ein Rattenfell", "ein makelloses Rattenfell"])

    def test_fumble_cuts_but_never_kills(self):
        self.give("DOLCH")
        self.char1.db.crafts = {"hunting": (50, 0)}
        corpse = self.verwerte(77, "Du rutschst ab und schneidest dich; die Leiche ist verdorben.")
        self.assertEqual(self.char1.traits.hp.value, 7)
        self.assertEqual(corpse.db.harvested, "abgezogen")
        self.assertEqual(self.names(), ["ein Dolch"])
        self.assertEqual(self.char1.craft_state("hunting"), (50, 0))
        self.assertIn("hp", self.char1.db.recovery)
        self.char1.traits.hp.current = 1
        self.verwerte(77, "Du rutschst ab und schneidest dich")
        self.assertEqual(self.char1.traits.hp.value, 1)
        self.char1.stop_recovery("hp")

    def test_others_see_it_and_looting_still_works(self):
        self.give("DOLCH")
        seen = []
        self.char2.msg = lambda text=None, **kwargs: seen.append(str(text))
        self.verwerte(5)
        self.assertIn("Char macht sich an einer Leiche zu schaffen.", "".join(seen))
        self.call(CmdPluendere(), "Leiche", "Die Leiche hat nichts bei sich.")

    def test_hunting_grows_by_doing(self):
        self.give("DOLCH")
        for _attempt in range(10):
            self.verwerte(50)
        # zehn Fehlschläge: zehn Prozent
        self.assertEqual(self.char1.craft_state("hunting"), (10, 0))
        self.verwerte(50)
        self.assertEqual(self.char1.craft_state("hunting"), (10, 1))
        # mit 10 % gelingt eine 7 schon
        self.verwerte(
            7, "Du verwertest die Leiche und gewinnst ein Rattenfell.|Jagen steigt auf 11 %."
        )
        self.assertEqual(self.char1.craft_state("hunting"), (11, 1))

    def test_hunting_is_not_raised_with_growth_points(self):
        self.assertNotIn("hunting", self.char1.growth_options())
        self.assertNotIn("hunting", regeln.SKILLS)

    # zerlege

    def test_zerlege(self):
        sword = self.give("KRUMMSCHWERT")
        armour = self.give("LEDER_TORSO")
        whole = armour.get_numbered_name(1, self.char1, return_string=True)
        self.char1.equip(sword)
        self.call(CmdZerlege(), "", "Was willst du zerlegen?")
        self.call(CmdZerlege(), "Besen", "Du trägst nichts bei dir, das 'Besen' heißt.")
        self.call(
            CmdZerlege(),
            "das Krummschwert",
            "Du zerlegst das Krummschwert. Übrig bleibt ein zerbrochenes Krummschwert.",
        )
        self.assertEqual(self.char1.equipped(), [])
        worn = named(armour, self.char1, case="akk")  # vorher: Das Stück gibt es danach nicht mehr
        text = self.call(CmdZerlege(), armour.key)
        self.assertIn(f"Du zerlegst {worn}.", text)
        self.assertIn("zerfetzt", text)
        self.assertNotIn(whole, text)
        self.assertFalse(any(isinstance(obj, Gear) for obj in self.char1.contents))
        materials = sorted(
            tag
            for obj in self.char1.contents
            for tag in obj.tags.get(category="crafting_material", return_list=True)
        )
        self.assertEqual(materials, ["eisen", "leder"])
        # ein Rest lässt sich nicht noch einmal zerlegen
        self.call(
            CmdZerlege(),
            "das zerbrochene Krummschwert",
            "Das zerbrochene Krummschwert lässt sich nicht zerlegen.",
        )
