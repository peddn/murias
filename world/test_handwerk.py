"""
Tests für das Handwerk: Leichen verwerten, Ausrüstung zerlegen
(`commands/handwerk.py`) und das Handwerk Jagen, das durch Gebrauch wächst.

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from evennia.contrib.base_systems.german.german import named
from evennia.prototypes.spawner import spawn
from evennia.utils.test_resources import EvenniaCommandTest

from commands.handwerk import CmdVerwerte, CmdZerlege
from commands.kampf import CmdPluendere
from typeclasses.corpse import Corpse
from typeclasses.gear import Gear

from . import regeln
from .testhilfe import NeutralTexts, listen, spawn_at


class TestCrafting(NeutralTexts, EvenniaCommandTest):
    """Läuft mit den Einstellungen des Spiels: `char1` ist eine Figur von murias."""

    def give(self, prototype_key):
        """Erzeugt ein Stück im Besitz von `char1`."""
        return spawn_at(prototype_key, self.char1)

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

    # Art und Leiche

    def test_kind_of_mob_and_corpse(self):
        # Tiere tragen "tier" (siehe `test_gegner`); hier der Humanoide, dessen
        # Leiche sich nicht verwerten lässt
        orc = spawn("ORK")[0]
        self.assertTrue(orc.tags.has("humanoid", category="art"))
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
        seen = listen(self.char2)
        self.verwerte(5)
        self.assertIn("Char macht sich an einer Leiche zu schaffen.", "".join(seen))
        self.call(CmdPluendere(), "Leiche", "Die Leiche hat nichts bei sich.")

    def test_only_hunters_may_harvest(self):
        # Evennias Sperre `cmd:tag(jäger, gilde)`: Wer die Marke nicht hat,
        # hat den Befehl nicht. Die Marke setzt man im Spiel mit
        # `tag me = Jäger:gilde`; Evennia schreibt sie klein.
        self.assertFalse(CmdVerwerte().access(self.char1, "cmd"))
        self.char1.tags.add("Jäger", category="gilde")
        self.assertTrue(CmdVerwerte().access(self.char1, "cmd"))
        self.assertEqual(self.char1.guilds(), ["jäger"])

    def test_hunting_is_not_raised_with_growth_points(self):
        self.assertNotIn("hunting", self.char1.growth_options())
        self.assertNotIn("hunting", regeln.SKILLS)

    # zerlege

    def test_zerlege(self):
        self.char1.tags.add("schmiede", category="gilde")
        self.char1.tags.add("schneider", category="gilde")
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

    def test_zerlege_only_what_the_own_guild_makes(self):
        for key in ("KURZBOGEN", "SCHLEUDER", "KLEINER_SCHILD", "LEDER_TORSO", "DOLCH"):
            self.give(key)
        refusals = {
            "Kurzbogen": "Den Kurzbogen zu zerlegen ist Sache der Jägergilde.",
            "Schleuder": "Die Schleuder zu zerlegen ist Sache der Jägergilde.",
            "Lederwams": "Das Lederwams zu zerlegen ist Sache der Schneider.",
            "Schild": "Den kleinen Schild zu zerlegen ist Sache der Schmiede.",
            "Dolch": "Den Dolch zu zerlegen ist Sache der Schmiede.",
        }
        for name, refusal in refusals.items():
            with self.subTest(name=name):
                self.call(CmdZerlege(), name, refusal)
        self.assertEqual(len(self.names()), 5)
        # Wer in der Jägergilde ist, zerlegt Fernwaffen, aber sonst nichts
        self.char1.tags.add("jäger", category="gilde")
        self.call(CmdZerlege(), "Kurzbogen", "Du zerlegst den Kurzbogen.")
        self.call(CmdZerlege(), "Schleuder", "Du zerlegst die Schleuder.")
        self.call(CmdZerlege(), "Dolch", refusals["Dolch"])
