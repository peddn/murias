"""
Tests für den Kampf: der Ablauf einer Runde (`world/kampf.py`), Gegner
(`typeclasses/mobs.py`) und die Befehle (`commands/kampf.py`).

Gewürfelt wird nicht: Alle Würfe der Figuren laufen über
`typeclasses.characters.roll`, das die Tests durch eine feste Folge von
Ergebnissen ersetzen.

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from evennia import TICKER_HANDLER
from evennia.prototypes.spawner import spawn
from evennia.utils.test_resources import EvenniaCommandTest

from commands.kampf import CmdAttackiere, CmdAufgeben, CmdPluendere
from typeclasses.corpse import DECAY_KEY, Corpse
from typeclasses.gear import Gear
from typeclasses.mobs import Ork, Ratte

from . import kampf, prototypes, regeln
from .testhilfe import NeutralTexts, listen, spawn_at


class TestCombat(NeutralTexts, EvenniaCommandTest):
    """
    `char1` und `char2` sind Menschen mit den Startwerten: alle
    Charakteristiken 8, Trefferpunkte 8, Ausweichen 18, die Kampffertigkeiten
    16, kein Schadensbonus. Die Ratte hat 6 Trefferpunkte, Nahkampf 35,
    Ausweichen 40 und zieht vom Schaden 1W6 ab.
    """

    def setUp(self):
        super().setUp()
        # der Zeitgeber der Erholung lebt im Speicher und überdauert sonst
        # den Test, der ihn angemeldet hat
        TICKER_HANDLER.clear()
        self.addCleanup(TICKER_HANDLER.clear)
        # jeder Treffer landet am Torso, damit die Meldungen feststehen
        zone = patch("world.kampf.roll", return_value=1)
        zone.start()
        self.addCleanup(zone.stop)
        self.seen = {}
        for who in (self.char1, self.char2):
            self.listen(who)

    def listen(self, who):
        """Sammelt, was jemand zu lesen bekommt, in `self.seen[who]`."""
        self.seen[who] = listen(who)

    def mob(self, prototype_key="RATTE"):
        """Erzeugt einen Gegner im Raum von `char1`."""
        return spawn_at(prototype_key, self.room1)

    def give(self, prototype_key):
        """Erzeugt ein Stück im Besitz von `char1` und legt es an."""
        item = spawn_at(prototype_key, self.char1)
        self.assertEqual(self.char1.equip(item), "")
        return item

    def round(self, *rolls):
        """Spielt eine Runde mit genau diesen Würfen, in ihrer Reihenfolge."""
        with patch("typeclasses.characters.roll", side_effect=list(rolls)) as roll:
            still_fighting = kampf.run_round(self.room1)
        self.assertEqual(roll.call_count, len(rolls), "nicht alle Würfe wurden gebraucht")
        return still_fighting

    def text(self, who):
        """Was jemand seit dem letzten Aufruf gelesen hat."""
        lines = "\n".join(self.seen[who])
        self.seen[who].clear()
        return lines

    # Gegner

    def test_rat(self):
        rat = self.mob()
        self.assertIsInstance(rat, Ratte)
        self.assertEqual((rat.level, rat.xp_value, rat.traits.hp.max), (1, 5, 6))
        self.assertEqual(rat.traits.close.value, 35)
        self.assertEqual(rat.traits.dodge.value, 40)
        self.assertEqual(rat.damage_modifier, (-1, 6))
        self.assertEqual((rat.gender, rat.plural), ("f", "Ratten"))
        self.assertEqual(rat.attack_skill(), "close")
        self.assertEqual(rat.parry_skill(), "close")
        self.assertEqual(rat.attack_phrase(), "einem Biss")
        self.assertEqual(rat.get_display_desc(self.char1), "(Probetext.)")
        self.assertTrue(rat.access(self.char1, "attack"))

    def test_orc(self):
        orc = self.mob("ORK")
        self.assertIsInstance(orc, Ork)
        self.assertEqual(orc.characteristics["str"], 14)
        # Grundwert 11, auf Stufe 3 zwei Fünftel mehr
        self.assertEqual((orc.level, orc.xp_value, orc.traits.hp.max), (3, 25, 16))
        self.assertEqual(orc.traits.close.value, 40)
        self.assertEqual(
            [orc.db.slots[name]["item"].key for name in ("haupthand", "nebenhand")],
            ["Krummschwert", "Schild"],
        )
        self.assertEqual(
            sorted(item.db.ruin_chance for item in orc.contents), [50, 50, 98, 98, 98, 98]
        )
        # Leder in jeder Zone
        self.assertEqual([orc.armour_at(zone) for zone in regeln.ZONES], [2, 2, 2, 2])
        self.assertTrue(orc.has_zones)
        self.assertEqual(orc.attack_weapon().key, "Krummschwert")
        self.assertEqual(orc.attack_phrase(), "dem Krummschwert")

    def test_what_a_character_fights_with(self):
        self.assertEqual(self.char1.attack_skill(), "unarmed")
        self.assertEqual(self.char1.parry_skill(), "unarmed")
        self.assertEqual(self.char1.attack_phrase(), "der Faust")
        self.assertEqual(self.char1.armour_at("torso"), 0)
        shield = self.give("KLEINER_SCHILD")
        # nur ein Schild: Er dient auch zum Zuschlagen
        self.assertEqual(self.char1.attack_weapon(), shield)
        self.assertEqual(self.char1.parry_skill(), "close")
        sword = self.give("KURZSCHWERT")
        self.assertEqual(self.char1.attack_weapon(), sword)
        self.assertEqual(self.char1.attack_phrase(), "dem Kurzschwert")
        self.give("KETTEN_TORSO")
        self.assertEqual(self.char1.armour_at("torso"), 5)
        # nur dort, wo das Teil sitzt
        self.assertEqual(self.char1.armour_at("kopf"), 0)
        # mit einem Bogen schießt man, parieren lässt sich damit nicht
        self.char1.unequip(sword)
        self.char1.unequip(shield)
        self.give("KURZBOGEN")
        self.assertEqual(self.char1.attack_skill(), "ranged")
        self.assertEqual(self.char1.parry_skill(), "unarmed")

    # Beginn und Ende

    def test_start_attack(self):
        rat = self.mob()
        with patch("world.kampf.run_round", return_value=True) as run_round:
            self.assertEqual(kampf.start_attack(self.char1, rat), "")
            run_round.assert_called_once_with(self.room1)
            self.assertEqual(self.char1.db.combat_target, rat)
            self.assertEqual(rat.db.combat_target, self.char1)  # sie wehrt sich
            self.assertEqual(len(self.room1.scripts.get(kampf.MANAGER_KEY)), 1)
            self.assertEqual(self.text(self.char1), "Du greifst die Ratte an.")
            self.assertEqual(self.text(self.char2), "Char greift die Ratte an.")
            self.assertEqual(kampf.start_attack(self.char1, rat), "Du greifst die Ratte schon an.")
            # ein zweiter Gegner: kein zweites Skript, das neue Ziel ersetzt das alte
            other = self.mob()
            self.assertEqual(kampf.start_attack(self.char1, other), "")
            self.assertEqual(self.char1.db.combat_target, other)
            self.assertEqual(len(self.room1.scripts.get(kampf.MANAGER_KEY)), 1)

    def test_start_attack_refused(self):
        self.assertIn("Dich selbst", kampf.start_attack(self.char1, self.char1))
        self.assertEqual(
            kampf.start_attack(self.char1, self.obj1), "Das kannst du nicht angreifen."
        )
        self.assertEqual(
            kampf.start_attack(self.char1, self.char2), "Char2 kannst du nicht angreifen."
        )
        self.assertIsNone(self.char1.db.combat_target)
        self.assertFalse(self.room1.scripts.get(kampf.MANAGER_KEY))

    def test_manager_removes_itself_when_the_fight_is_over(self):
        rat = self.mob()
        with patch("world.kampf.run_round", return_value=False):
            kampf.start_attack(self.char1, rat)
        self.assertFalse(self.room1.scripts.get(kampf.MANAGER_KEY))

    def test_no_fight_no_rolls(self):
        self.mob()
        self.assertFalse(self.round())

    # Runden

    def test_miss(self):
        rat = self.mob()
        self.char1.db.combat_target = rat
        self.assertTrue(self.round(90))
        self.assertEqual(self.text(self.char1), "Du verfehlst die Ratte.")
        self.assertEqual(self.text(self.char2), "Char verfehlt die Ratte.")
        self.assertEqual(rat.traits.hp.value, 6)
        # auch ein Fehlschlag reizt sie: Von jetzt an wehrt sie sich
        self.assertEqual(rat.db.combat_target, self.char1)

    def test_hit_and_retaliation(self):
        rat = self.mob()
        self.char1.db.combat_target = rat
        # Angriff 10 gelingt, Ausweichen 80 misslingt, Faust 1W4 zeigt 3
        self.assertTrue(self.round(10, 80, 3))
        self.assertEqual(rat.traits.hp.value, 3)
        self.assertEqual(self.text(self.char1), "Du triffst die Ratte mit der Faust: 3 Schaden.")
        self.assertEqual(self.text(self.char2), "Char trifft die Ratte mit der Faust.")
        self.assertEqual(rat.db.combat_target, self.char1)

    def test_the_better_skill_acts_first(self):
        rat = self.mob()
        self.char1.db.combat_target = rat
        rat.db.combat_target = self.char1
        # Ratte (35) vor Char (16): Biss 20 gelingt, Ausweichen 50 misslingt,
        # Abzug 1W6 zeigt 2, Biss 1W4 zeigt 4; dann verfehlt Char mit 90
        self.assertTrue(self.round(20, 50, 2, 4, 90))
        self.assertEqual(self.char1.traits.hp.value, 6)
        self.assertEqual(
            self.text(self.char1),
            "Die Ratte trifft dich mit einem Biss am Torso: 2 Schaden.\nDu verfehlst die Ratte.",
        )
        self.assertEqual(
            self.text(self.char2),
            "Die Ratte trifft Char mit einem Biss am Torso.\nChar verfehlt die Ratte.",
        )

    def test_dodge_and_parry(self):
        rat = self.mob()
        rat.db.combat_target = self.char1
        # ohne Waffe weicht Char aus (18)
        self.assertTrue(self.round(20, 18))
        self.assertEqual(self.char1.traits.hp.value, 8)
        self.assertEqual(self.text(self.char1), "Die Ratte greift dich an, doch du weichst aus.")
        self.assertEqual(
            self.text(self.char2), "Die Ratte greift Char an, doch der Angriff geht ins Leere."
        )
        # mit dem Kurzschwert pariert Char: Nahkampf 46, besser als Ausweichen 18
        self.give("KURZSCHWERT")
        self.char1.traits.close.points = 30
        self.assertTrue(self.round(20, 46))
        self.assertEqual(self.char1.traits.hp.value, 8)
        self.assertEqual(self.text(self.char1), "Die Ratte greift dich an, doch du parierst.")
        self.assertEqual(
            self.text(self.char2), "Die Ratte greift Char an, doch der Angriff wird pariert."
        )

    def test_every_further_defence_is_harder(self):
        first, second = self.mob(), self.mob()
        first.db.combat_target = second.db.combat_target = self.char1
        self.char1.traits.dodge.points = 40  # Ausweichen 58
        # beide Angriffe gelingen; 50 reicht für die erste Abwehr, nicht für
        # die zweite (58 - 20); Abzug 2, Biss 4
        self.assertTrue(self.round(20, 50, 20, 50, 2, 4))
        self.assertEqual(self.char1.traits.hp.value, 6)

    def test_critical_hit_ignores_armour(self):
        rat = self.mob()
        rat.db.combat_target = self.char1
        self.give("KETTEN_TORSO")
        # 22 ist ein Pasch unter 35; höchster Schaden ist 4 - 1 = 3
        self.assertTrue(self.round(22, 50))
        self.assertEqual(self.char1.traits.hp.value, 5)
        self.assertEqual(
            self.text(self.char1),
            "|rVolltreffer!|n Die Ratte trifft dich mit einem Biss am Torso: 3 Schaden.",
        )

    def test_only_the_piece_in_the_hit_zone_protects(self):
        rat = self.mob()
        rat.db.combat_target = self.char1
        helmet = spawn("KETTEN_KOPF")[0]
        helmet.location = self.char1
        self.assertEqual(self.char1.equip(helmet), "")
        # der Wurf für die Zone zeigt 95: Kopf, dort sitzt der Helm
        with patch("world.kampf.roll", return_value=95) as zone:
            self.round(20, 50, 2, 4)
            zone.assert_called_once_with(1, 100)
        self.assertEqual(self.char1.traits.hp.value, 8)
        self.assertEqual(
            self.text(self.char1),
            "Die Ratte trifft dich am Kopf, doch deine Rüstung fängt den Treffer ab.",
        )
        # 75: Arme, dort trägt die Figur nichts
        with patch("world.kampf.roll", return_value=75):
            self.round(20, 50, 2, 4)
        self.assertEqual(self.char1.traits.hp.value, 6)
        self.assertEqual(
            self.text(self.char1), "Die Ratte trifft dich mit einem Biss am Arm: 2 Schaden."
        )

    def test_animals_have_no_zones_in_the_messages(self):
        rat = self.mob()
        self.char1.db.combat_target = rat
        self.give("LANGSCHWERT")
        self.char1.traits.close.points = 30
        rat.traits.hp.current = 6
        self.round(10, 80, 3)
        self.assertIn("Du triffst die Ratte mit dem Langschwert: 3 Schaden.", self.text(self.char1))

    def test_fumble_costs_the_next_action(self):
        rat = self.mob()
        self.char1.db.combat_target = rat
        # 99 ist ein Pasch über 16
        self.assertTrue(self.round(99))
        self.assertEqual(
            self.text(self.char1),
            "Du verfehlst die Ratte.\n|yDu patzt und gerätst ins Straucheln.|n",
        )
        self.assertEqual(
            self.text(self.char2), "Char verfehlt die Ratte.\nChar gerät ins Straucheln."
        )
        # die Ratte wehrt sich jetzt und verfehlt mit 90; Char setzt aus
        self.assertTrue(self.round(90))
        self.assertEqual(self.text(self.char1), "Die Ratte verfehlt dich.\nDu fängst dich wieder.")
        self.assertTrue(self.round(90, 90))
        self.assertEqual(self.text(self.char1), "Die Ratte verfehlt dich.\nDu verfehlst die Ratte.")

    def test_fumbled_defence(self):
        rat = self.mob()
        rat.db.combat_target = self.char1
        self.round(20, 99, 2, 4)
        self.assertTrue(self.char1.ndb.combat_stunned)
        self.assertEqual(self.char1.traits.hp.value, 6)

    def corpses(self, room=None):
        """Die Leichen in einem Raum."""
        return [obj for obj in (room or self.room1).contents if isinstance(obj, Corpse)]

    def kill_orc(self, loot_roll):
        """`char1` erschlägt einen Ork; jeder Wurf auf die Beute zeigt `loot_roll`."""
        orc = self.mob("ORK")
        orc.traits.hp.current = 3
        self.char1.db.combat_target = orc
        orc.db.combat_target = self.char1
        if not self.char1.equipped("hand"):
            self.give("LANGSCHWERT")
            self.char1.traits.close.points = 30  # 46, vor dem Ork mit 40
        # Angriff 10 gelingt, Parade 80 misslingt, Langschwert 1W8 zeigt 6,
        # davon gehen 2 in die Lederrüstung
        with patch("typeclasses.mobs.roll", return_value=loot_roll):
            still_fighting = self.round(10, 80, 6)
        return orc, still_fighting

    def test_mob_dies(self):
        orc, still_fighting = self.kill_orc(loot_roll=1)
        self.assertFalse(still_fighting)
        self.assertIsNone(orc.pk)
        self.assertIsNone(self.char1.db.combat_target)
        self.assertEqual(
            self.text(self.char1),
            "Du triffst den Ork mit dem Langschwert am Torso: 4 Schaden.\n"
            "|gDu hast den Ork besiegt.|n\nDu gewinnst 25 Erfahrung.",
        )
        self.assertIn("Der Ork bricht zusammen.", self.text(self.char2))
        self.assertEqual((self.char1.level, self.char1.xp), (1, 25))
        # am Boden liegt nur die Leiche; was der Ork trug, ist in ihr
        on_floor = [obj.key for obj in self.room1.contents]
        self.assertEqual(on_floor.count("Leiche"), 1)
        for key in ("Krummschwert", "Schild", "Edelstein", *self.leather()):
            self.assertNotIn(key, on_floor)
        corpse = self.corpses()[0]
        self.assertEqual(corpse.db.desc, "Die übel zugerichtete Leiche eines Orks.")
        # jeder Wurf zeigte 1: Alles ist unbrauchbar, und ein Edelstein ist dabei
        self.assertEqual(
            self.names(corpse, armour=False),
            ["ein Edelstein", "ein gespaltener mittlerer Schild", "ein zerbrochenes Krummschwert"],
        )
        self.assertEqual(self.leather_in(corpse), {"zerfetzt": 4})
        self.assertFalse(any(isinstance(obj, Gear) for obj in corpse.contents))

    def leather(self):
        """Die Namen der vier Rüstungsteile aus Leder, wie sie gerade heißen."""
        return [vars(prototypes)[key]["key"] for key in regeln.armour_set("LEDER")]

    def names(self, holder, armour=True):
        """Was in etwas liegt, mit Artikel, sortiert; auf Wunsch ohne die Rüstungsteile."""
        return sorted(
            obj.get_numbered_name(1, self.char1, return_string=True)
            for obj in holder.contents
            if armour or obj.key not in self.leather()
        )

    def leather_in(self, holder):
        """Zählt die Rüstungsteile aus Leder in etwas, nach ihrem Eigenschaftswort."""
        found = {}
        for obj in holder.contents:
            if obj.key in self.leather():
                found[obj.adjective] = found.get(obj.adjective, 0) + 1
        return found

    def test_gear_survives_or_breaks_by_the_roll(self):
        # 60 liegt über den 50 % von Waffe und Schild: Sie bleiben heil. Die
        # Rüstungsteile aus Leder gehen fast immer kaputt (98 %); für den
        # Edelstein (10 %) reicht es nicht.
        self.kill_orc(loot_roll=60)
        corpse = self.corpses()[0]
        self.assertEqual(
            self.names(corpse, armour=False), ["ein Krummschwert", "ein mittlerer Schild"]
        )
        self.assertEqual(self.leather_in(corpse), {"zerfetzt": 4})
        sword = [obj for obj in corpse.contents if obj.key == "Krummschwert"][0]
        self.assertIsInstance(sword, Gear)
        self.assertIsNone(sword.db.ruin_chance)
        # was heil blieb, lässt sich benutzen
        sword.location = self.char1
        self.char1.unequip(self.char1.attack_weapon())
        self.assertEqual(self.char1.equip(sword), "")

    def test_rat_leaves_an_empty_corpse(self):
        rat = self.mob()
        rat.traits.hp.current = 1
        self.char1.db.combat_target = rat
        self.round(10, 80, 3)
        self.assertEqual(self.corpses()[0].contents, [])
        self.assertEqual(self.corpses()[0].db.desc, "Die übel zugerichtete Leiche einer Ratte.")
        self.assertEqual(self.char1.xp, 5)

    def test_experience_is_shared(self):
        self.char2.db.combat_target = None
        orc = self.mob("ORK")
        orc.traits.hp.current = 3
        self.char2.db.combat_target = orc
        self.char1.db.combat_target = orc
        self.give("LANGSCHWERT")
        self.char1.traits.close.points = 30
        self.char1.level = 5  # zwei Stufen über dem Ork: vier Zehntel weniger
        with patch("typeclasses.mobs.roll", return_value=100):
            self.round(10, 80, 6)
        self.assertIsNone(self.char2.db.combat_target)
        self.assertEqual(self.char1.xp, 8)  # 25 * 0,6 / 2 = 7,5
        self.assertEqual(self.char2.xp, 12)  # 25 / 2 = 12,5
        self.assertIn("Du gewinnst 12 Erfahrung.", self.text(self.char2))

    def test_pluendere(self):
        self.kill_orc(loot_roll=1)
        del self.char1.msg  # `call` liest wieder mit
        self.call(CmdPluendere(), "", "Was willst du plündern?")
        self.call(CmdPluendere(), "Char2", "Char2 lässt sich nicht plündern.")
        text = self.call(CmdPluendere(), "Leiche", "Du plünderst die Leiche und nimmst ")
        for name in ("einen Edelstein", "ein zerbrochenes Krummschwert", "zerfetzte"):
            self.assertIn(name, text)
        self.assertEqual(self.corpses()[0].contents, [])
        self.assertEqual(len(self.char1.contents), 8)  # dazu das eigene Langschwert
        self.assertIn("Char plündert eine Leiche.", self.text(self.char2))
        self.call(CmdPluendere(), "Leiche", "Die Leiche hat nichts bei sich.")

    def test_corpse_cannot_be_carried_and_decays(self):
        from evennia.contrib.base_systems.german import CmdNimm

        self.kill_orc(loot_roll=1)
        corpse = self.corpses()[0]
        del self.char1.msg
        self.call(CmdNimm(), "Leiche", "Eine Leiche trägst du nicht mit dir herum.")
        script = corpse.scripts.get(DECAY_KEY)[0]
        self.assertEqual((script.interval, script.repeats), (regeln.CORPSE_DECAY, 1))
        corpse.decay()
        self.assertEqual(self.corpses(), [])
        on_floor = sorted(obj.key for obj in self.room1.contents)
        for key in ("Krummschwert", "Schild", *self.leather()):
            self.assertIn(key, on_floor)
        self.assertIn("Eine Leiche zerfällt zu Staub.", self.text(self.char2))

    def test_player_dies_and_returns(self):
        rat = self.mob()
        rat.db.combat_target = self.char1
        self.char1.db.combat_target = rat
        self.char1.home = self.room2
        sword = self.give("LANGSCHWERT")
        self.char1.traits.hp.current = 2
        self.char1.xp = 90
        self.assertFalse(
            self.round(
                20,
                50,
                2,
                4,
            )
        )
        self.assertEqual(self.char1.location, self.room2)
        self.assertEqual(self.char1.traits.hp.value, 1)
        self.assertIsNone(self.char1.db.combat_target)
        self.assertIsNone(rat.db.combat_target)
        text = self.text(self.char1)
        self.assertIn("|rDie Ratte hat dich besiegt.|n", text)
        self.assertIn("|rDu stirbst.|n", text)
        self.assertIn("sie liegt bei deiner Leiche. Du verlierst 22 Erfahrung.", text)
        self.assertIn("Char bricht zusammen.", self.text(self.char2))
        # ein Viertel der Erfahrung der Stufe ist fort, die Stufe bleibt
        self.assertEqual((self.char1.level, self.char1.xp), (1, 68))
        # alles liegt in der Leiche am Ort des Kampfs, nichts ist mehr angelegt
        self.assertEqual(self.char1.contents, [])
        self.assertEqual(self.char1.equipped(), [])
        corpse = self.corpses()[0]
        self.assertEqual(corpse.contents, [sword])
        self.assertEqual(corpse.db.desc, "Die übel zugerichtete Leiche von Char.")
        # die Ratte bekommt dafür nichts
        self.assertEqual(rat.xp, 0)

    def test_opponent_gone(self):
        rat = self.mob()
        self.char1.db.combat_target = rat
        rat.location = self.room2
        self.assertFalse(self.round())
        self.assertEqual(self.text(self.char1), "Dein Gegner ist nicht mehr hier.")
        self.assertIsNone(self.char1.db.combat_target)

    def test_looting_skips_empty_corpses(self):
        # die eigene Habe liegt in einer von mehreren Leichen
        from typeclasses.corpse import create_corpse

        create_corpse(self.char2, "von Char2")
        full = create_corpse(self.char2, "von Char2")
        spawn_at("HOLZ", full)
        self.call(CmdPluendere(), "Leiche", "Du plünderst die Leiche und nimmst ein Holz.")
        self.call(CmdPluendere(), "Leiche", "Die Leiche hat nichts bei sich.")

    def test_who_leaves_the_room_stops_attacking(self):
        # sonst hieße es bei der Rückkehr "Du greifst ... schon an", und
        # keine Runde liefe mehr
        rat = self.mob()
        with patch("world.kampf.CombatManager"):
            self.assertEqual(kampf.start_attack(self.char1, rat), "")
            self.char1.move_to(self.room2, quiet=True)
            self.assertIsNone(self.char1.db.combat_target)
            self.assertFalse(self.round())
            self.char1.move_to(self.room1, quiet=True)
            self.assertEqual(kampf.start_attack(self.char1, rat), "")
            self.assertEqual(self.char1.db.combat_target, rat)

    def test_who_logs_out_stops_attacking(self):
        rat = self.mob()
        self.char1.db.combat_target = rat
        self.char1.at_post_unpuppet(self.account)
        self.assertIsNone(self.char1.db.combat_target)

    def test_a_target_without_a_running_fight_can_be_attacked_again(self):
        # nach einem Neustart oder einem ausgelaufenen Takt bleibt das Ziel
        # an der Figur stehen; der Angriff beginnt dann neu
        rat = self.mob()
        self.char1.db.combat_target = rat
        self.assertEqual(kampf.start_attack(self.char1, rat), "")
        self.assertTrue(self.room1.scripts.get(kampf.MANAGER_KEY))
        self.assertEqual(kampf.start_attack(self.char1, rat), "Du greifst die Ratte schon an.")
        self.room1.scripts.get(kampf.MANAGER_KEY)[0].delete()

    def test_bow_only_until_pressed(self):
        rat = self.mob()
        self.give("KURZBOGEN")
        self.char1.traits.ranged.points = 30  # 46, vor der Ratte
        self.char1.db.combat_target = rat
        rat.db.combat_target = self.char1
        # Schuss 10 trifft ohne Abwehr, Bogen 1W8 zeigt 3; dann beißt die
        # Ratte: 20, Ausweichen 50 misslingt, Abzug 2, Biss 4
        self.assertTrue(self.round(10, 3, 20, 50, 2, 4))
        self.assertEqual(rat.traits.hp.value, 3)
        self.assertIn("Du triffst die Ratte mit dem Kurzbogen: 3 Schaden.", self.text(self.char1))
        # jetzt ist sie heran: kein Schuss mehr, sie verfehlt mit 90
        self.assertTrue(self.round(90))
        self.assertIn(
            "Im Nahkampf kannst du mit dem Kurzbogen nichts ausrichten.", self.text(self.char1)
        )
        self.assertEqual(rat.traits.hp.value, 3)

    # Befehle

    def test_attackiere_and_aufgeben(self):
        del self.char1.msg  # `call` liest wieder mit
        rat = self.mob()
        self.call(CmdAttackiere(), "", "Wen willst du angreifen?")
        self.call(CmdAttackiere(), "Char2", "Char2 kannst du nicht angreifen.")
        self.call(CmdAufgeben(), "", "Du greifst niemanden an.")
        with patch("world.kampf.run_round", return_value=True):
            self.call(CmdAttackiere(), "die Ratte", "Du greifst die Ratte an.")
        self.assertEqual(self.char1.db.combat_target, rat)
        self.call(CmdAufgeben(), "", "Du lässt von der Ratte ab.")
        self.assertIsNone(self.char1.db.combat_target)
        self.assertEqual(rat.db.combat_target, self.char1)
        self.assertIn("Char lässt von der Ratte ab.", self.text(self.char2))

    # Erholung

    def test_wounds_start_recovery_but_not_during_the_fight(self):
        rat = self.mob()
        rat.db.combat_target = self.char1
        self.round(20, 50, 2, 4)
        self.assertEqual(self.char1.traits.hp.value, 6)
        self.assertEqual(dict(self.char1.db.recovery), {"hp": 60})  # Konstitution 8
        self.text(self.char1)
        # solange die Ratte angreift, tut der Zeitgeber nichts
        self.assertTrue(self.char1.in_combat())
        self.char1.recover("hp")
        self.assertEqual(self.char1.traits.hp.value, 6)
        self.assertEqual(self.text(self.char1), "")
        kampf.stop_attack(rat)
        self.assertFalse(self.char1.in_combat())
        self.char1.recover("hp")
        self.assertEqual(self.text(self.char1), "|gTP +1|n (7 von 8)")
        self.char1.recover("hp")
        self.assertEqual(self.text(self.char1), "|gTP +1|n (8 von 8)")
        # voll: Die Erholung hat sich abgemeldet
        self.assertEqual(dict(self.char1.db.recovery), {})
        self.char1.recover("hp")
        self.assertEqual(self.text(self.char1), "")
        self.assertEqual(self.char1.traits.hp.value, 8)

    def test_recovery_of_magic_points_and_tempo(self):
        self.char1.traits.get("pow").base = 14
        self.char1.traits.mp.current = 12
        self.char1.start_recovery("mp")
        self.char1.start_recovery("mp")  # ein zweites Mal ändert nichts
        self.char1.start_recovery("hp")  # voll: nichts zu tun
        self.assertEqual(dict(self.char1.db.recovery), {"mp": 30})
        self.char1.recover("mp")
        self.assertEqual(self.text(self.char1), "|cMP +1|n (13 von 14)")
        self.char1.stop_recovery("mp")
        self.assertEqual(dict(self.char1.db.recovery), {})

    def test_knocked_out_player_recovers(self):
        rat = self.mob()
        rat.db.combat_target = self.char1
        self.char1.home = self.room2
        self.char1.traits.hp.current = 2
        self.round(20, 50, 2, 4)
        self.assertEqual(self.char1.traits.hp.value, 1)
        # ohne Erfahrung ist auch von keinem Verlust die Rede
        self.assertNotIn("Erfahrung", self.text(self.char1))
        self.assertIn("hp", self.char1.db.recovery)
        self.char1.recover("hp")
        self.assertEqual(self.char1.traits.hp.value, 2)
        self.assertEqual(len(self.corpses()), 1)

    def test_entering_a_wounded_character_starts_recovery(self):
        self.char1.traits.hp.current = 5
        self.assertIsNone(self.char1.db.recovery)
        self.char1.at_post_puppet()
        self.assertEqual(dict(self.char1.db.recovery), {"hp": 60})

    def test_dead_mob_leaves_no_timer(self):
        rat = self.mob()
        rat.traits.hp.current = 3
        rat.start_recovery("hp")
        self.assertEqual(len(TICKER_HANDLER.all(60)[60]), 1)  # Konstitution 8: alle 60 s
        self.char1.db.combat_target = rat
        self.give("LANGSCHWERT")
        self.char1.traits.close.points = 30
        self.round(10, 80, 6)
        self.assertIsNone(rat.pk)
        self.assertEqual((TICKER_HANDLER.all(60) or {60: {}})[60], {})
