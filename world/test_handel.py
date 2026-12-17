"""
Tests für den Handel: das Angebot (`world/handel.py`) und die Klasse
`Merchant` (`typeclasses/npcs.py`).

    evennia test --settings settings.py world

"""

from unittest.mock import patch

from django.test import SimpleTestCase
from evennia.utils import create
from evennia.utils.test_resources import EvenniaCommandTest

from typeclasses.money import create_money, money_of
from typeclasses.npcs import Merchant

from . import handel, regeln
from .handel import ankauf, ware
from .npcs import angesprochen, sagt
from .testhilfe import spawn_at


class TestWares(SimpleTestCase):
    """Angebot und Bestellung als Daten, ohne Datenbank."""

    wares = [
        ware("GETRAENK", 30),
        ware("GEMUESEEINTOPF", 200, rezept="gemüseeintopf"),
        ware("KRAEUTERSUPPE", 250, rezept="kräutersuppe"),
    ]

    def test_wanted(self):
        self.assertEqual(handel.wanted("will 3"), "3")
        self.assertEqual(handel.wanted("Ich will den Eintopf!"), "Eintopf")
        self.assertEqual(handel.wanted("ich will eine Kräutersuppe, bitte"), "Kräutersuppe, bitte")
        self.assertIsNone(handel.wanted("zeig mir dein angebot"))
        self.assertIsNone(handel.wanted("ich will"))
        self.assertIsNone(handel.wanted("willkommen"))

    def test_find(self):
        find = handel.find
        self.assertEqual(find(self.wares, "2").prototype, "GEMUESEEINTOPF")
        self.assertIsNone(find(self.wares, "0"))
        self.assertIsNone(find(self.wares, "4"))
        self.assertEqual(find(self.wares, "Getränk").prototype, "GETRAENK")
        self.assertEqual(find(self.wares, "gemüse").prototype, "GEMUESEEINTOPF")
        self.assertEqual(find(self.wares, "eintopf").prototype, "GEMUESEEINTOPF")
        # nicht eindeutig oder nicht im Angebot
        self.assertIsNone(find(self.wares, "e"))
        self.assertIsNone(find(self.wares, "dolch"))

    def test_making(self):
        # ohne Rezept und Schritte wird die Ware hervorgeholt
        self.assertEqual(handel.making(ware("GETRAENK", 30)), ([], 0))
        # die Schritte des Rezepts, ohne die Fassung für den Hersteller
        steps, duration = handel.making(self.wares[1])
        self.assertEqual(duration, regeln.CRAFT_DURATION)
        self.assertEqual(steps[1], ("gibt Gemüse in den Topf.", "gibt etwas in einen Topf."))
        # eigene Schritte gehen vor; ein einzelner Satz gilt für alle
        own = ware(
            "GEMUESEEINTOPF",
            200,
            rezept="gemüseeintopf",
            schritte=["rührt.", ("würzt mit Dost.", "streut etwas hinein.")],
            dauer=4,
        )
        self.assertEqual(
            handel.making(own),
            ([("rührt.", "rührt."), ("würzt mit Dost.", "streut etwas hinein.")], 4),
        )
        self.assertEqual(handel.making(own._replace(duration=None))[1], regeln.CRAFT_DURATION)
        self.assertEqual(handel.making(ware("NAHRUNG", 5, schritte=["a."]))[1], 10)

    def test_purchase_price_follows_quality(self):
        self.assertEqual(regeln.purchase_price(8), 8)
        self.assertEqual(regeln.purchase_price(8, "erstklassig"), 12)
        self.assertEqual(regeln.purchase_price(8, "minderwertig"), 4)
        # auch die Wörter vom Verwerten; andere Wörter ändern nichts
        self.assertEqual(regeln.purchase_price(8, "makellos"), 12)
        self.assertEqual(regeln.purchase_price(8, "zerschnitten"), 4)
        self.assertEqual(regeln.purchase_price(8, "zerbrochen alt"), 8)
        self.assertEqual(regeln.purchase_price(5, "minderwertig"), 3)
        self.assertEqual(regeln.purchase_price(1, "minderwertig"), 1)

    def test_offer_for(self):
        buys = [ankauf("fell", 8), ankauf("eisen", 20)]
        self.assertEqual(handel.offer_for(buys, ["fell"]), 8)
        self.assertEqual(handel.offer_for(buys, ["eisen"], "erstklassig"), 30)
        self.assertIsNone(handel.offer_for(buys, ["holz"]))
        self.assertIsNone(handel.offer_for(buys, []))
        self.assertIsNone(handel.offer_for([], ["fell"]))

    def test_label(self):
        self.assertEqual(handel.label(self.wares[1]), "Gemüseeintopf")


class Kraemer(Merchant):
    """Ein Händler für die Tests."""

    grammar = {"gender": "m", "plural": "Krämer"}
    guild = "köche"
    wares = [
        ware("GETRAENK", 30),
        ware(
            "GEMUESEEINTOPF",
            200,
            dauer=4,
            schritte=["rührt.", ("würzt mit Dost.", "streut etwas hinein.")],
        ),
    ]
    buys = [ankauf("fell", 8), ankauf("eisen", 20)]
    triggers = [
        angesprochen("keller", ablauf=[sagt("Unten.")]),
        angesprochen(ablauf=[sagt("Dazu weiß ich nichts.")]),
    ]


class TestMerchant(EvenniaCommandTest):
    """Kaufen im Gespräch, mit Datenbank."""

    def setUp(self):
        super().setUp()
        # die Zeitgeber sammeln statt warten; `tick` löst den nächsten aus
        self.pending = []
        collect = lambda time, func, *a, **kw: self.pending.append((time, func, a)) or Task()
        for target in ("typeclasses.npcs.delay", "world.npcs.delay"):
            patcher = patch(target, side_effect=collect)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.shop = create.create_object(Kraemer, key="Krämer", location=self.room1)
        self.seen, self.seen2 = [], []
        for char, seen in ((self.char1, self.seen), (self.char2, self.seen2)):
            char.msg = lambda text=None, seen=seen, **kwargs: seen.append(
                str(text[0] if isinstance(text, tuple) else text)
            )
        create_money(1000, self.char1)

    def tick(self, count=1):
        """Löst die nächsten wartenden Zeitgeber aus, den kürzesten zuerst."""
        for _ in range(count):
            first = min(self.pending, key=lambda entry: entry[0])
            self.pending.remove(first)
            _time, func, args = first
            func(*args)

    def order_stew(self):
        """Bestellt den Eintopf; der Händler nennt den Preis und wartet."""
        self.char1.execute_cmd("sag zu krämer will 2")

    def test_offer(self):
        self.char1.execute_cmd("sag zu krämer Zeig mir dein Angebot")
        self.assertEqual(
            self.seen[1:],
            [
                'Der Krämer sagt: "Ich biete an:"',
                "  1. Getränk, 30 Lapis\n  2. Gemüseeintopf, 200 Lapis",
            ],
        )
        self.assertEqual(self.seen2[1:], self.seen[1:])

    def test_order_by_number_or_name(self):
        self.char1.execute_cmd("sag zu krämer will 2")
        self.assertEqual(self.shop.ndb.order["item"].prototype, "GEMUESEEINTOPF")
        self.shop.drop_order()
        self.char1.execute_cmd("sag zu krämer ich will den eintopf")
        self.assertEqual(self.shop.ndb.order["item"].prototype, "GEMUESEEINTOPF")

    def test_he_names_the_price_and_makes_nothing_yet(self):
        self.order_stew()
        self.assertEqual(self.seen[-1], 'Der Krämer sagt: "Gemüseeintopf: 200 Lapis bitte."')
        self.assertEqual(list(self.shop.contents), [])
        self.assertEqual([time for time, _func, _args in self.pending], [handel.PAYMENT_WAIT])

    def test_after_paying_he_makes_it_and_hands_it_over(self):
        self.char2.tags.add("köche", category="gilde")
        self.order_stew()
        self.char1.execute_cmd("gib krämer 250 lapis")
        self.assertEqual(self.seen[-1], "Du gibst dem Krämer 250 Lapis.")
        self.tick()
        # Wechselgeld, dann die Schritte über die Dauer verteilt
        self.assertEqual(
            self.seen[-2:], ["Der Krämer gibt dir 50 Lapis zurück.", "Der Krämer rührt."]
        )
        self.assertEqual(self.pending[-1][0], 2)
        self.tick()
        # Köche sehen die genaue Fassung
        self.assertEqual(self.seen[-1], "Der Krämer streut etwas hinein.")
        self.assertEqual(self.seen2[-1], "Der Krämer würzt mit Dost.")
        self.tick()
        self.assertEqual(
            self.seen[-2:],
            [
                'Der Krämer sagt: "Den Gemüseeintopf, bitte sehr."',
                "Der Krämer gibt dir einen Gemüseeintopf.",
            ],
        )
        self.assertEqual(self.seen2[-1], "Der Krämer gibt Char einen Gemüseeintopf.")
        self.assertEqual((money_of(self.char1), money_of(self.shop)), (800, 200))
        self.assertIn("Gemüseeintopf", [obj.key for obj in self.char1.contents])
        self.assertIsNone(self.shop.ndb.order)

    def test_a_ware_without_steps_is_fetched(self):
        self.char1.execute_cmd("sag zu krämer will getränk")
        self.assertEqual(self.seen[-1], 'Der Krämer sagt: "Getränk: 30 Lapis bitte."')
        self.char1.execute_cmd("gib krämer 30 lapis")
        self.tick()
        self.assertEqual(
            self.seen[-3:],
            [
                "Der Krämer holt Getränk hervor.",
                'Der Krämer sagt: "Das Getränk, bitte sehr."',
                "Der Krämer gibt dir ein Getränk.",
            ],
        )

    def test_too_little_comes_back(self):
        self.order_stew()
        self.char1.execute_cmd("gib krämer 150 lapis")
        self.tick()
        self.assertEqual(
            self.seen[-2:],
            [
                'Der Krämer sagt: "Das reicht nicht. 200 Lapis bitte."',
                "Der Krämer gibt dir 150 Lapis zurück.",
            ],
        )
        self.assertEqual((money_of(self.char1), money_of(self.shop)), (1000, 0))
        self.assertFalse(self.shop.ndb.order["paid"])

    def test_only_the_customer_pays(self):
        create_money(500, self.char2)
        self.order_stew()
        self.char2.execute_cmd("gib krämer 200 lapis")
        self.tick()
        self.assertEqual(self.seen2[-1], "Der Krämer gibt dir 200 Lapis zurück.")
        self.assertEqual(money_of(self.char2), 500)
        self.assertFalse(self.shop.ndb.order["paid"])

    def test_he_gives_back_whatever_he_is_given(self):
        dagger = spawn_at("DOLCH", self.char1)
        self.char1.execute_cmd("gib krämer dolch")
        self.tick()
        self.assertEqual(self.seen[-1], "Der Krämer gibt dir den Dolch zurück.")
        self.assertEqual(dagger.location, self.char1)
        # auch Geld ohne Bestellung
        self.char1.execute_cmd("gib krämer 100 lapis")
        self.tick()
        self.assertEqual(self.seen[-1], "Der Krämer gibt dir 100 Lapis zurück.")
        self.assertEqual((money_of(self.char1), money_of(self.shop)), (1000, 0))
        # und Geld, das nach der Zahlung noch kommt
        self.order_stew()
        self.char1.execute_cmd("gib krämer 200 lapis")
        self.tick()
        self.char1.execute_cmd("gib krämer 200 lapis")
        self.tick()
        self.assertEqual(self.seen[-1], "Der Krämer gibt dir 200 Lapis zurück.")
        self.assertEqual(money_of(self.shop), 200)

    def test_an_unpaid_order_lapses_without_consequences(self):
        self.order_stew()
        # zehn Sekunden ohne Zahlung
        self.tick()
        self.assertEqual(self.seen[-1], 'Der Krämer sagt: "Dann nicht."')
        self.assertIsNone(self.shop.ndb.order)
        self.assertEqual(list(self.shop.contents), [])
        # er ist nicht nachtragend
        self.char1.execute_cmd("sag zu krämer keller")
        self.assertEqual(self.seen[-1], 'Der Krämer sagt: "Unten."')
        self.order_stew()
        self.assertTrue(self.shop.ndb.order)

    def test_leaving_without_paying(self):
        self.order_stew()
        self.char1.location = self.room2
        count = len(self.seen2)
        self.tick()
        self.assertIsNone(self.shop.ndb.order)
        # dem Gegangenen sagt er nichts hinterher
        self.assertEqual(len(self.seen2), count)

    def test_paid_and_gone_he_keeps_it_for_the_guest(self):
        self.order_stew()
        self.char1.execute_cmd("gib krämer 200 lapis")
        self.tick()
        self.char1.location = self.room2
        self.tick(2)
        self.assertEqual(self.seen2[-1], "Der Krämer packt den Gemüseeintopf für später beiseite.")
        self.assertEqual([obj.key for obj in self.shop.contents], ["Lapis", "Gemüseeintopf"])
        self.assertIsNone(self.shop.ndb.order)
        # ein anderer bekommt ihn nicht; der Händler bedient weiter
        self.char2.execute_cmd("sag zu krämer keller")
        self.assertEqual(self.seen2[-1], 'Der Krämer sagt: "Unten."')
        # zurück und angesprochen: Er gibt die Ware
        self.char1.location = self.room1
        self.char1.execute_cmd("sag zu krämer hallo")
        self.assertEqual(
            self.seen[-2:],
            [
                'Der Krämer sagt: "Den Gemüseeintopf, wie bestellt."',
                "Der Krämer gibt dir einen Gemüseeintopf.",
            ],
        )
        self.assertIn("Gemüseeintopf", [obj.key for obj in self.char1.contents])
        self.assertEqual(self.shop.db.kept, {})

    def test_one_customer_at_a_time(self):
        self.order_stew()
        self.char2.execute_cmd("sag zu krämer will 1")
        self.assertEqual(self.seen2[-1], 'Der Krämer sagt: "Einen Moment."')
        self.char2.execute_cmd("sag zu krämer angebot")
        self.assertEqual(self.seen2[-1], 'Der Krämer sagt: "Einen Moment."')
        self.assertEqual(self.shop.ndb.order["customer"], self.char1)
        # auch die Auslöser ruhen so lange
        count = len(self.seen2)
        self.char2.execute_cmd("sag zu krämer keller")
        self.assertEqual(len(self.seen2), count + 1)

    def test_an_attack_ends_the_order_and_refunds(self):
        self.order_stew()
        self.char1.execute_cmd("gib krämer 200 lapis")
        self.tick()
        self.shop.react("angegriffen", self.char2)
        self.assertIsNone(self.shop.ndb.order)
        self.assertEqual(self.seen[-1], "Der Krämer gibt dir 200 Lapis zurück.")
        self.assertEqual((money_of(self.char1), money_of(self.shop)), (1000, 0))

    def test_unknown_ware_and_other_wishes(self):
        self.shop.triggers = [angesprochen("keller", ablauf=[sagt("Unten.")])]
        self.char1.execute_cmd("sag zu krämer will einen dolch")
        self.assertEqual(self.seen[-1], 'Der Krämer sagt: "Das habe ich nicht."')
        # "will" ohne Ware geht erst an die Auslöser
        self.char1.execute_cmd("sag zu krämer ich will wissen was im keller ist")
        self.assertEqual(self.seen[-1], 'Der Krämer sagt: "Unten."')
        # nicht angesprochen: keine Bestellung
        self.char1.execute_cmd("sag ich will 2")
        self.assertIsNone(self.shop.ndb.order)

    def test_he_names_what_he_buys(self):
        self.char1.execute_cmd("sag zu krämer was ist dein ankauf")
        self.assertEqual(
            self.seen[1:],
            ['Der Krämer sagt: "Ich kaufe:"', "  Fell, 8 Lapis\n  Eisen, 20 Lapis"],
        )
        self.shop.buys = []
        self.char1.execute_cmd("sag zu krämer ankauf")
        self.assertEqual(self.seen[-1], 'Der Krämer sagt: "Ich kaufe nichts."')

    def test_he_buys_what_is_on_his_list(self):
        hide = spawn_at("RATTENFELL", self.char1)
        self.char1.execute_cmd("gib krämer rattenfell")
        self.assertEqual(self.seen[-1], "Du gibst dem Krämer ein Rattenfell.")
        self.tick()
        self.assertEqual(self.seen[-1], "Der Krämer gibt dir 8 Lapis.")
        self.assertEqual(money_of(self.char1), 1008)
        # das Gekaufte verschwindet, das Geld entsteht neu
        self.assertFalse(hide.pk)
        self.assertEqual(list(self.shop.contents), [])

    def test_quality_changes_the_price(self):
        for adjective, price in (("makellos", 12), ("zerschnitten", 4)):
            hide = spawn_at("RATTENFELL", self.char1)
            hide.adjective = adjective
            self.char1.execute_cmd("gib krämer rattenfell")
            self.tick()
            self.assertEqual(self.seen[-1], f"Der Krämer gibt dir {price} Lapis.")

    def test_a_ruined_piece_sells_as_its_material(self):
        sword = spawn_at("KURZSCHWERT", self.char1)
        sword.ruin()
        self.char1.execute_cmd("gib krämer kurzschwert")
        self.tick()
        self.assertEqual(self.seen[-1], "Der Krämer gibt dir 20 Lapis.")
        # ein heiles Stück und anderes kauft er nicht
        for key, name in (("KURZSCHWERT", "kurzschwert"), ("HOLZ", "holz")):
            thing = spawn_at(key, self.char1)
            self.char1.execute_cmd(f"gib krämer {name}")
            self.tick()
            self.assertIn("zurück.", self.seen[-1])
            self.assertEqual(thing.location, self.char1)
        self.assertEqual(money_of(self.char1), 1020)

    def test_several_at_once(self):
        for _ in range(3):
            spawn_at("RATTENFELL", self.char1)
        self.char1.execute_cmd("gib krämer 3 rattenfelle")
        self.tick(3)
        self.assertEqual(money_of(self.char1), 1024)

    def test_the_haendler(self):
        self.shop.delete()
        spawn_at("HAENDLER", self.room1)
        self.char1.execute_cmd("sag zu händler angebot")
        self.assertIn("Axt, 80 Lapis", self.seen[-1])
        self.char1.execute_cmd("sag zu händler ankauf")
        self.assertIn("Fell, 8 Lapis", self.seen[-1])
        self.char1.execute_cmd("sag zu händler will axt")
        self.char1.execute_cmd("gib händler 80 lapis")
        self.tick()
        self.assertEqual(self.seen[-1], "Der Händler gibt dir eine Axt.")
        spawn_at("HOLZ", self.char1)
        self.char1.execute_cmd("gib händler holz")
        self.tick()
        self.assertEqual(self.seen[-1], "Der Händler gibt dir 6 Lapis.")
        self.assertEqual(money_of(self.char1), 926)

    def test_the_wirt_sells(self):
        self.shop.delete()
        wirt = spawn_at("WIRT", self.room1)
        self.char1.execute_cmd("sag zu wirt zeig mir dein angebot")
        self.assertIn("Gemüseeintopf, 200 Lapis", self.seen[-1])
        # Brot ist die Grundversorgung
        self.assertIn("Brot, 40 Lapis", self.seen[-1])
        self.char1.execute_cmd("sag zu wirt will eintopf")
        self.assertEqual(self.seen[-1], 'Der Wirt sagt: "Gemüseeintopf: 200 Lapis bitte."')
        self.char1.execute_cmd("gib wirt 200 lapis")
        self.tick()
        # die Schritte des Rezepts der Köche, für Nichtköche ungefähr
        self.assertEqual(self.seen[-1], "Der Wirt hantiert an der Feuerstelle.")
        self.tick(3)
        self.assertEqual(self.seen[-1], "Der Wirt gibt dir einen Gemüseeintopf.")
        self.assertEqual(money_of(wirt), 200)


class Task:
    """Ein Zeitgeber, wie `delay` ihn liefert, nur zum Abbestellen."""

    def cancel(self):
        """Tut nichts; die Tests lösen Zeitgeber von Hand aus."""
