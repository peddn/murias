"""
Tests für Ausrüstung: die Gegenstände (`typeclasses/gear.py`,
`world/prototypes.py`), die Plätze an der Figur
(`typeclasses/characters.py`) und die Befehle (`commands/ausruestung.py`).

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase

from evennia.contrib.base_systems.german.german import named
from evennia.prototypes.spawner import spawn
from evennia.utils.test_resources import EvenniaCommandTest

from commands.ausruestung import CmdAusruestung, CmdEntferne, CmdRueste, parse_rueste
from commands.default_cmdsets import CharacterCmdSet
from typeclasses.gear import Armour, Gear, Shield, Weapon

from . import prototypes, regeln
from .testhilfe import NeutralTexts


class TestParse(SimpleTestCase):
    """Die Eingabe von `rüste`, ohne Datenbank."""

    def test_parse_rueste(self):
        self.assertEqual(parse_rueste(" das Schwert aus"), (["das Schwert"], []))
        self.assertEqual(parse_rueste(" Schwert  AUS "), (["Schwert"], []))
        self.assertEqual(
            parse_rueste(" den Schild in Nebenhand aus"), (["den Schild"], ["nebenhand"])
        )
        self.assertEqual(
            parse_rueste(" den Zweihänder in haupthand und nebenhand aus"),
            (["den Zweihänder"], ["haupthand", "nebenhand"]),
        )
        # mehrere Gegenstände auf einmal
        self.assertEqual(
            parse_rueste(" das Schwert und den Schild aus"), (["das Schwert", "den Schild"], [])
        )
        self.assertEqual(
            parse_rueste(" Schwert, Schild UND Helm aus"), (["Schwert", "Schild", "Helm"], [])
        )
        for bad in (
            "",
            " aus",
            " das Schwert",
            " das Schwert in aus",
            " Schwertaus",
            # Plätze lassen sich nur für einen einzelnen Gegenstand nennen
            " Schwert und Schild in haupthand aus",
        ):
            self.assertIsNone(parse_rueste(bad), bad)


class TestPrototypes(SimpleTestCase):
    """Die Liste der Ausrüstung, ohne Datenbank."""

    def gear(self):
        """Alle Prototypen des Moduls, Name zu Wörterbuch."""
        return {
            name: value
            for name, value in vars(prototypes).items()
            if isinstance(value, dict)
            and name.isupper()
            and not name.startswith("_")
            and ".gear." in value["typeclass"]
        }

    def test_every_piece_is_well_formed(self):
        gear = self.gear()
        armour = [name for name, value in gear.items() if value["typeclass"].endswith("Armour")]
        self.assertEqual(len(gear) - len(armour), 17)
        for name, prototype in gear.items():
            with self.subTest(prototype=name):
                self.assertIn(prototype["gender"], ("m", "f", "n"))
                self.assertTrue(prototype["plural"])
                if prototype["typeclass"].endswith("Armour"):
                    self.assertIn(prototype["slot_type"], regeln.ZONES)
                    self.assertIn(prototype["armour_points"], regeln.ARMOUR_GRADES.values())
                    self.assertIn(prototype["material"], regeln.MATERIALS)
                    self.assertTrue(prototype["desc"])
                else:
                    regeln.parse_dice(prototype["damage"])
                    self.assertIn(prototype["slots_needed"], (1, 2))
                    self.assertIn(prototype["skill"], regeln.SKILLS)

    def test_every_grade_has_its_ordinary_piece_for_every_zone(self):
        # Startausrüstung und Gegner verlassen sich auf <STUFE>_<ZONE>; daneben
        # darf es beliebig viele Stücke mit denselben Werten geben
        gear = self.gear()
        for grade, points in regeln.ARMOUR_GRADES.items():
            for key, zone in zip(regeln.armour_set(grade), regeln.ZONES):
                with self.subTest(prototype=key):
                    self.assertEqual(
                        (gear[key]["slot_type"], gear[key]["armour_points"]), (zone, points)
                    )

    def test_pieces_with_the_same_values_can_differ_in_name_and_description(self):
        extra = prototypes._armour_piece(
            "LEDER", "beine", "Reithose", "f", "Reithosen", "Ein Probetext."
        )
        ordinary = self.gear()["LEDER_BEINE"]
        self.assertEqual((extra["key"], extra["desc"]), ("Reithose", "Ein Probetext."))
        for field in ("slot_type", "armour_points", "material", "ruined_adjective", "typeclass"):
            self.assertEqual(extra[field], ordinary[field], field)


class TestGear(NeutralTexts, EvenniaCommandTest):
    """Läuft mit den Einstellungen des Spiels: `char1` ist eine Figur von murias."""

    def give(self, *prototype_keys):
        """Erzeugt Stücke im Besitz von `char1` und liefert sie."""
        items = []
        for key in prototype_keys:
            item = spawn(key)[0]
            item.location = self.char1
            items.append(item)
        return items if len(items) > 1 else items[0]

    def slots(self):
        """Die Plätze von `char1`, Name zu Namen des Stücks oder None."""
        return {
            name: slot["item"] and slot["item"].key for name, slot in self.char1.db.slots.items()
        }

    def test_spawned_gear(self):
        sword, shield, armour, bow = self.give(
            "LANGSCHWERT", "GROSSER_SCHILD", "KETTEN_TORSO", "LANGBOGEN"
        )
        self.assertIsInstance(sword, Weapon)
        self.assertEqual((sword.damage, sword.slots_needed, sword.skill), ("1W8", 1, "close"))
        self.assertEqual((sword.gender, sword.plural), ("n", "Langschwerter"))
        self.assertIsInstance(shield, Shield)
        self.assertEqual((shield.key, shield.adjective, shield.damage), ("Schild", "groß", "1W8"))
        self.assertIsInstance(armour, Armour)
        self.assertEqual((armour.slot_type, armour.armour_points), ("torso", 5))
        self.assertEqual((bow.skill, bow.slots_needed), ("ranged", 2))

    def test_roll_damage(self):
        dagger = self.give("DOLCH")
        with patch("typeclasses.gear.roll", return_value=3) as roll:
            self.assertEqual(dagger.roll_damage(), 4)
            roll.assert_called_once_with(1, 4)

    def test_new_character_has_empty_slots(self):
        self.assertEqual(
            list(self.slots()), ["haupthand", "nebenhand", "kopf", "torso", "arme", "beine"]
        )
        self.assertEqual(set(self.slots().values()), {None})
        self.assertEqual(self.char1.equipped(), [])

    def test_equip_and_unequip(self):
        sword, shield, armour, dagger = self.give(
            "KURZSCHWERT", "KLEINER_SCHILD", "LEDER_TORSO", "DOLCH"
        )
        self.assertEqual(self.char1.equip(sword), "")
        self.assertEqual(self.char1.equip(shield), "")
        self.assertEqual(self.char1.equip(armour), "")
        self.assertEqual(
            self.slots(),
            {
                "haupthand": "Kurzschwert",
                "nebenhand": "Schild",
                "kopf": None,
                "torso": armour.key,
                "arme": None,
                "beine": None,
            },
        )
        self.assertEqual(self.char1.equipped(), [sword, shield, armour])
        self.assertEqual(self.char1.equipped("torso"), [armour])
        self.assertEqual(self.char1.equipped("hand"), [sword, shield])
        self.assertEqual(self.char1.equip(sword), "Das hast du schon angelegt.")
        self.assertEqual(self.char1.equip(dagger), "Du hast keine Hand frei.")
        self.assertEqual(self.char1.unequip(sword), ["haupthand"])
        self.assertEqual(self.char1.unequip(sword), [])
        self.assertEqual(self.char1.equip(dagger), "")
        self.assertEqual(self.slots()["haupthand"], "Dolch")
        self.assertIn(sword, self.char1.contents)

    def test_armour_pieces_go_to_their_zone_and_mix_freely(self):
        legs, helmet, second = self.give("LEDER_BEINE", "PLATTEN_KOPF", "STOFF_BEINE")
        self.assertEqual(self.char1.equip(legs), "")
        self.assertEqual(self.char1.equip(helmet), "")
        self.assertEqual(self.char1.slots_of(legs), ["beine"])
        self.assertEqual(self.char1.slots_of(helmet), ["kopf"])
        self.assertEqual(self.char1.equip(second), "Dort trägst du schon etwas.")
        self.assertEqual(
            self.char1.equip(self.give("STOFF_ARME"), ["kopf"]),
            "Das gehört nicht an den Platz Kopf.",
        )
        self.assertEqual(
            [self.char1.armour_at(zone) for zone in ("kopf", "torso", "arme", "beine")],
            [6, 0, 0, 2],
        )

    def test_old_characters_get_the_new_slots(self):
        sword, old_armour = self.give("KURZSCHWERT", "LEDER_TORSO")
        # eine Figur aus der Zeit vor den Rüstungsteilen
        self.char1.db.slots = {
            "haupthand": {"type": "hand", "item": sword},
            "nebenhand": {"type": "hand", "item": None},
            "körper": {"type": "body", "item": old_armour},
        }
        self.assertEqual(self.char1.armour_at("torso"), 0)
        self.assertTrue(self.char1.ensure_slots())
        self.assertEqual(list(self.char1.db.slots), list(regeln.DEFAULT_SLOTS))
        self.assertEqual(self.char1.equipped(), [sword])
        self.assertIn(old_armour, self.char1.contents)
        self.assertFalse(self.char1.ensure_slots())
        # beim Betreten der Figur geschieht das von selbst
        self.char1.db.slots = {"körper": {"type": "body", "item": None}}
        self.char1.at_post_puppet()
        self.assertEqual(list(self.char1.db.slots), list(regeln.DEFAULT_SLOTS))

    def test_two_handed(self):
        great, dagger = self.give("ZWEIHAENDER", "DOLCH")
        self.char1.equip(dagger, ["nebenhand"])
        self.assertEqual(self.char1.equip(great), "Dafür brauchst du beide Hände frei.")
        self.char1.unequip(dagger)
        self.assertEqual(self.char1.equip(great), "")
        self.assertEqual(self.char1.slots_of(great), ["haupthand", "nebenhand"])
        self.assertEqual(self.char1.equipped(), [great])
        self.assertEqual(self.char1.unequip(great), ["haupthand", "nebenhand"])

    def test_slots_survive_a_reload(self):
        sword = self.give("KURZSCHWERT")
        self.char1.equip(sword)
        self.char1.attributes.reset_cache()
        self.assertEqual(self.char1.db.slots["haupthand"]["item"], sword)

    def test_what_leaves_is_no_longer_equipped(self):
        sword, armour = self.give("KURZSCHWERT", "LEDER_TORSO")
        self.char1.equip(sword)
        self.char1.equip(armour)
        sword.move_to(self.room1, quiet=True, move_type="drop")
        self.assertEqual(self.slots()["haupthand"], None)
        armour.move_to(self.char2, quiet=True, move_type="give")
        self.assertEqual(self.char1.equipped(), [])

    def test_deleted_gear_leaves_no_trace(self):
        sword = self.give("KURZSCHWERT")
        self.char1.equip(sword)
        sword.delete()
        self.assertEqual(self.char1.equipped(), [])
        self.assertEqual(self.char1.equip(self.give("DOLCH")), "")
        self.assertEqual(self.slots()["haupthand"], "Dolch")

    def test_commands_are_available(self):
        cmdset = CharacterCmdSet()
        cmdset.at_cmdset_creation()
        for key, cls in (
            ("rüste", CmdRueste),
            ("entferne", CmdEntferne),
            ("ausrüstung", CmdAusruestung),
            ("besitz", None),
        ):
            self.assertTrue(cmdset.get(key), key)
            if cls:
                self.assertIsInstance(cmdset.get(key), cls)

    def test_rueste(self):
        sword, shield, armour, great = self.give(
            "KURZSCHWERT", "MITTLERER_SCHILD", "LEDER_TORSO", "ZWEIHAENDER"
        )
        self.call(CmdRueste(), "", "Verwendung: rüste <Gegenstand> aus")
        self.call(CmdRueste(), "das Kurzschwert", "Verwendung: rüste <Gegenstand> aus")
        self.call(CmdRueste(), "Besen aus", "Du trägst nichts bei dir, das 'Besen' heißt.")
        self.call(CmdRueste(), "das Kurzschwert aus", "Du nimmst das Kurzschwert in die Hand.")
        self.call(CmdRueste(), "Kurzschwert aus", "Das hast du schon angelegt.")
        self.call(CmdRueste(), "den Zweihänder aus", "Dafür brauchst du beide Hände frei.")
        self.call(
            CmdRueste(),
            "den mittleren Schild in torso aus",
            "Das gehört nicht an den Platz Torso.",
        )
        self.call(
            CmdRueste(),
            "den mittleren Schild in körper aus",
            "Einen Platz „körper“ hast du nicht.",
        )
        self.call(
            CmdRueste(),
            "den mittleren Schild in Nebenhand aus",
            "Du nimmst den mittleren Schild in die Hand.",
        )
        worn = named(armour, self.char1, case="akk")
        self.call(CmdRueste(), f"{worn} aus", f"Du legst {worn} an.")
        self.assertEqual(self.char1.slots_of(armour), ["torso"])
        self.assertEqual(self.char1.equipped(), [sword, shield, armour])

    def test_rueste_several_at_once(self):
        sword, shield, helmet = self.give("KURZSCHWERT", "MITTLERER_SCHILD", "LEDER_KOPF")
        text = self.call(
            CmdRueste(),
            f"das Kurzschwert, den mittleren Schild und {named(helmet, self.char1, case='akk')} aus",
        )
        self.assertIn("Du nimmst das Kurzschwert in die Hand.", text)
        self.assertIn("Du nimmst den mittleren Schild in die Hand.", text)
        self.assertIn(f"Du legst {named(helmet, self.char1, case='akk')} an.", text)
        self.assertEqual(self.char1.equipped(), [sword, shield, helmet])
        # was nicht geht, hält die anderen nicht auf
        self.char1.unequip(shield)
        text = self.call(CmdRueste(), "Besen und den mittleren Schild aus")
        self.assertIn("Du trägst nichts bei dir, das 'Besen' heißt.", text)
        self.assertEqual(self.char1.slots_of(shield), ["nebenhand"])
        # eine Absage nennt dann das Stück
        text = self.call(CmdRueste(), "Kurzschwert und Schild aus")
        self.assertIn("Das Kurzschwert: Das hast du schon angelegt.", text)
        self.assertIn("Der mittlere Schild: Das hast du schon angelegt.", text)
        self.call(
            CmdRueste(), "Kurzschwert und Schild in haupthand aus", "Verwendung: rüste <Gegenstand>"
        )

    def test_rueste_two_handed_and_what_others_see(self):
        self.give("ZWEIHAENDER")
        seen = []
        self.char2.msg = lambda text=None, **kwargs: seen.append(str(text))
        self.call(CmdRueste(), "Zweihänder aus", "Du nimmst den Zweihänder in beide Hände.")
        self.assertIn("Char nimmt einen Zweihänder in beide Hände.", "".join(seen))

    def test_only_gear_can_be_equipped(self):
        self.obj1.location = self.char1
        self.call(CmdRueste(), "Obj aus", "Obj lässt sich nicht anlegen.")
        rest = self.give("LEDER_TORSO").ruin()
        name = named(rest, self.char1)
        self.call(
            CmdRueste(),
            f"{named(rest, self.char1, case='akk')} aus",
            f"{name[:1].upper()}{name[1:]} lässt sich nicht anlegen.",
        )
        self.assertNotIsInstance(self.obj1, Gear)

    def test_entferne(self):
        sword, armour = self.give("KURZSCHWERT", "LEDER_TORSO")
        self.char1.equip(sword)
        self.char1.equip(armour)
        worn = named(armour, self.char1, case="akk")
        self.call(CmdEntferne(), "", "Was willst du ablegen?")
        self.call(CmdEntferne(), "Dolch", "Du hast nichts angelegt, das 'Dolch' heißt.")
        self.call(CmdEntferne(), "das Kurzschwert", "Du steckst das Kurzschwert weg.")
        self.call(CmdEntferne(), worn, f"Du legst {worn} ab.")
        self.call(CmdEntferne(), "Kurzschwert", "Du hast nichts angelegt, das 'Kurzschwert' heißt.")
        self.assertEqual(self.char1.equipped(), [])
        self.assertEqual(len(self.char1.contents), 2)

    def test_ausruestung(self):
        great, armour = self.give("ZWEIHAENDER", "LEDER_TORSO")
        text = self.call(CmdAusruestung(), "")
        self.assertIn("Haupthand: nichts", text)
        self.char1.equip(great)
        self.char1.equip(armour)
        text = self.call(CmdAusruestung(), "")
        self.assertIn("Haupthand: ein Zweihänder", text)
        self.assertIn("Nebenhand: ein Zweihänder", text)
        piece = armour.get_numbered_name(1, self.char1, return_string=True)
        self.assertIn(f"Torso:     {piece} (Rüstung 2)", text)
        self.assertIn("Kopf:      nichts", text)

    def test_ruined_gear_is_no_gear(self):
        armour, shield, sword = self.give("LEDER_TORSO", "MITTLERER_SCHILD", "KRUMMSCHWERT")
        armour_key = armour.key
        self.char1.equip(sword)
        rest = sword.ruin()
        self.assertIsNone(sword.pk)
        self.assertEqual(self.char1.equipped(), [])
        self.assertEqual(rest.location, self.char1)
        self.assertNotIsInstance(rest, Gear)
        self.assertEqual(
            (rest.key, rest.gender, rest.adjective), ("Krummschwert", "n", "zerbrochen")
        )
        # der Rest ist eine Einheit Eisen für das Handwerk
        self.assertTrue(rest.tags.has("eisen", category="crafting_material"))
        self.assertEqual(rest.db.desc, "Zu nichts mehr zu gebrauchen. Rohstoff: Eisen.")
        names = [
            thing.get_numbered_name(1, self.char1, return_string=True)
            for thing in (rest, shield.ruin())
        ]
        self.assertEqual(
            names, ["ein zerbrochenes Krummschwert", "ein gespaltener mittlerer Schild"]
        )
        torn = armour.ruin()
        self.assertEqual((torn.key, torn.adjective), (armour_key, "zerfetzt"))

    def test_materials_and_words_come_from_the_prototype(self):
        expected = {
            "DOLCH": ("eisen", "zerbrochen"),
            "KEULE": ("holz", "zerbrochen"),
            "LANGBOGEN": ("holz", "zerbrochen"),
            "SCHLEUDER": ("leder", "zerrissen"),
            "GROSSER_SCHILD": ("holz", "gespalten"),
            "STOFF_KOPF": ("stoff", "zerrissen"),
            "LEDER_TORSO": ("leder", "zerfetzt"),
            "KETTEN_ARME": ("eisen", "zerrissen"),
            "PLATTEN_BEINE": ("eisen", "zerbeult"),
        }
        for key, (material, word) in expected.items():
            item = self.give(key)
            with self.subTest(prototype=key):
                self.assertEqual((item.material, item.ruined_adjective), (material, word))
                rest = item.ruin()
                self.assertTrue(rest.tags.has(material, category="crafting_material"))
                self.assertTrue(rest.adjective.startswith(word))

    def test_gear_without_a_word_is_simply_destroyed(self):
        from evennia import create_object

        thing = create_object(Gear, key="Helm", location=self.char1)
        thing.set_grammar(gender="m", plural="Helme")
        rest = thing.ruin()
        self.assertEqual(
            rest.get_numbered_name(1, self.char1, return_string=True), "ein zerstörter Helm"
        )
        self.assertEqual(rest.db.desc, "Zu nichts mehr zu gebrauchen.")
        self.assertEqual(rest.tags.get(category="crafting_material", return_list=True), [])

    def test_every_gear_prototype_names_a_material(self):
        for name, prototype in TestPrototypes().gear().items():
            self.assertIn(prototype["material"], regeln.MATERIALS, name)
            self.assertTrue(prototype["ruined_adjective"], name)

    def test_dagger_is_a_hunting_knife(self):
        self.assertTrue(self.give("DOLCH").tags.has("jagdmesser", category="crafting_tool"))
        self.assertFalse(self.give("KURZSCHWERT").tags.has("jagdmesser", category="crafting_tool"))
