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

Ein **Gildenmeister** (`GuildMaster`) nimmt im Gespräch in seine Gilde
auf. Ein **Händler** (`Merchant`) ist ein NPC mit einem Angebot; gekauft wird
im Gespräch. Wie man ein Angebot schreibt, steht in `world/handel.py`.

"""

from evennia.contrib.base_systems.german.german import named
from evennia.prototypes.spawner import spawn
from evennia.utils.utils import delay

from world import handel, npcs, prototypes, regeln

from .mobs import Mob
from .money import Money, create_money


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
        trigger = npcs.matching(self.triggers, event, words, actor)
        if not trigger:
            return False
        if running := self.ndb.routine:
            if event != npcs.ATTACKED:
                return False
            running.stop()
        steps = (npcs.wait(0), *trigger.steps) if later else trigger.steps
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


def guild_master_triggers(guild):
    """
    Die Auslöser eines Gildenmeisters als einfache Vorlage: Er nennt seine
    Gilde, nimmt auf, wer beitreten will und darf, und sagt den anderen,
    warum es nicht geht. Die Sätze überschreibt der Besitzer, indem er der
    Klasse eigene `triggers` gibt.

    Args:
        guild (str): Ein Schlüssel von `regeln.GUILDS`.

    Returns:
        list: Die Auslöser.

    """
    name = regeln.GUILDS[guild]["name"]
    join_words = ("beitreten", "beitritt", "aufnehmen", "aufnahme", "mitglied", "ja")
    return [
        npcs.addressed(
            *join_words,
            when=npcs.can_join(guild),
            steps=[npcs.says("Willkommen."), npcs.joins(guild)],
        ),
        npcs.addressed(
            *join_words,
            when=npcs.member_of(guild),
            steps=[npcs.says("Du bist schon Mitglied.")],
        ),
        npcs.addressed(
            *join_words,
            steps=[npcs.says(f"Du gehörst schon {regeln.MAX_GUILDS} Gilden an. Mehr geht nicht.")],
        ),
        npcs.addressed(
            when=npcs.member_of(guild),
            steps=[npcs.says(f"Du bist Mitglied der {name}.")],
        ),
        npcs.addressed(
            steps=[npcs.says(f"Ich bin der Gildenmeister der {name}. Willst du beitreten?")],
        ),
    ]


class GuildMaster(Npc):
    """
    Ein Gildenmeister: Bei ihm tritt man im Gespräch einer Gilde bei
    (`sag zu gildenmeister ich will beitreten`). Eine Figur kann höchstens
    `regeln.MAX_GUILDS` Gilden angehören.

    Unterklassen setzen:

    Attribute:
        guild (str): Die Gilde, ein Schlüssel von `regeln.GUILDS`.
        triggers (list): Eigene Auslöser; ohne Angabe die Vorlage aus
            `guild_master_triggers`.

    """

    guild = None
    grammar = {"gender": "m", "plural": "Gildenmeister"}

    def __init_subclass__(cls, **kwargs):
        """Gibt einer Unterklasse mit Gilde die Vorlage der Auslöser."""
        super().__init_subclass__(**kwargs)
        if cls.guild and "triggers" not in cls.__dict__:
            cls.triggers = guild_master_triggers(cls.guild)
            if "desc" not in cls.__dict__:
                cls.desc = f"Der Gildenmeister der {regeln.GUILDS[cls.guild]['name']}."


class Merchant(Npc):
    """
    Ein Händler: ein NPC mit einem Angebot. Gekauft wird im Gespräch
    (`world/handel.py`): Auf das Stichwort "angebot" nennt er seine Waren,
    auf "will <Nummer oder Name>" nennt er den Preis und wartet auf das
    Geld; erst nach der Zahlung stellt er die Ware her und gibt sie. Er
    bedient einen Gast zur Zeit. Was man ihm sonst gibt, gibt er zurück. Daneben gelten seine Auslöser wie bei jedem
    NPC.

    Unterklassen setzen zusätzlich:

    Er kann auch kaufen: Auf "ankauf" nennt er, was er nimmt und was er
    zahlt; man gibt ihm die Ware, und er zahlt. Die Preise sind fest, das
    Gekaufte verschwindet.

    Attribute:
        wares (list): Das Angebot, siehe `world/handel.py`.
        buys (list): Was er kauft, siehe `world/handel.py`.
        guild (str): Die Gilde, deren Mitglieder beim Herstellen die genaue
            Fassung der Schritte sehen; ohne Angabe sehen sie alle.
        trade_texts (dict): Eigene Sätze statt derer in `TRADE_TEXTS`.

    """

    wares = ()
    buys = ()
    guild = None
    trade_texts = {}

    # Was der Händler beim Handeln sagt und tut; einfache Vorlagen, die
    # der Besitzer in `trade_texts` der Unterklasse überschreibt. `{ware}`
    # wird zum Namen der Ware, `{preis}` zum Preis mit Währung.
    TRADE_TEXTS = {
        # sagt er vor der Liste seiner Waren
        "offer": "Ich biete an:",
        # sagt er, wenn er nichts anbietet
        "nothing": "Ich habe nichts anzubieten.",
        # sagt er vor der Liste dessen, was er kauft
        "buying": "Ich kaufe:",
        # sagt er, wenn er nichts kauft
        "buys_nothing": "Ich kaufe nichts.",
        # sagt er, wenn er nicht versteht, was bestellt wurde
        "unknown": "Das habe ich nicht.",
        # sagt er, wenn er gerade jemanden bedient
        "busy": "Einen Moment.",
        # tut er bei einer Ware ohne Schritte
        "fetch": "holt {ware} hervor.",
        # sagt er auf eine Bestellung
        "price": "{ware}: {preis} bitte.",
        # sagt er, wenn niemand zahlt
        "lapsed": "Dann nicht.",
        # sagt er, wenn das Geld nicht reicht
        "short": "Das reicht nicht. {preis} bitte.",
        # sagt er bei der Übergabe
        "handover": "{ware}, bitte sehr.",
        # tut er, wenn der Gast gezahlt hat und gegangen ist
        "aside": "packt {ware} für später beiseite.",
        # sagt er, wenn der Gast zurückkommt und ihn anspricht
        "kept": "{ware}, wie bestellt.",
    }

    def trade_text(self, key, item=None, thing=None):
        """
        Ein Satz des Händlers mit eingesetzten Namen.

        Args:
            key (str): Ein Schlüssel von `TRADE_TEXTS`.
            item (Ware, optional): Die Ware, um die es geht.
            thing (Object, optional): Das hergestellte Ding, für seinen
                Namen mit Artikel.

        Returns:
            str: Der Satz.

        """
        text = self.trade_texts.get(key) or self.TRADE_TEXTS[key]
        if item:
            name = named(thing, None, case="akk") if thing else handel.label(item)
            if text.startswith("{ware}"):
                name = name[:1].upper() + name[1:]
            text = text.replace("{ware}", name).replace("{preis}", self.price_text(item.price))
        return text

    @staticmethod
    def price_text(amount):
        """Ein Betrag mit dem Namen der Währung, etwa "200 Lapis"."""
        return f"{amount} {prototypes.LAPIS['key']}"

    def say(self, text):
        """Der Händler sagt etwas."""
        npcs.perform(self, npcs.says(text), None)

    def do(self, text):
        """Der Händler tut etwas, das der Raum liest."""
        npcs.perform(self, npcs.does(text), None)

    def react(self, event, actor=None, words=(), later=False):
        """
        Wie bei jedem NPC, aber nicht, solange er jemanden bedient. Ein
        Angriff beendet die Bestellung.

        Args:
            event (str): Das Ereignis.
            actor (Object, optional): Wer es ausgelöst hat.
            words (iterable, optional): Die Wörter dazu.
            later (bool, optional): Erst nach den Meldungen des Befehls.

        Returns:
            bool: Ob ein Ablauf begonnen hat.

        """
        if event == npcs.ATTACKED:
            self.drop_order()
        elif self.ndb.order:
            return False
        return super().react(event, actor, words, later=later)

    def at_heard(self, speaker, text, addressed=False):
        """
        Wer den Händler anspricht, kann nach dem Angebot fragen oder
        bestellen; alles andere geht an die Auslöser. Wer etwas bezahlt hat
        und gegangen ist, bekommt es jetzt.

        Args:
            speaker (Object): Wer spricht.
            text (str): Was er sagt.
            addressed (bool, optional): Ob der Händler angesprochen ist.

        """
        if getattr(speaker, "is_mob", False):
            return
        if addressed and not self.in_combat() and self._hand_over_kept(speaker):
            return
        if addressed and not self.in_combat():
            words = npcs.words_of(text)
            wish = handel.wanted(text)
            item = handel.find(list(self.wares), wish) if wish else None
            if item or handel.OFFER_WORD in words:
                if self.ndb.order or self.ndb.routine:
                    self.say(self.trade_text("busy"))
                elif item:
                    self.take_order(speaker, item)
                else:
                    self.show_offer()
                return
            if handel.PURCHASE_WORD in words:
                self.show_purchases()
                return
            if wish:
                # "will" ohne passende Ware: erst die Auslöser ("ich will
                # wissen, was im Keller ist"), sonst hat er es nicht
                busy = self.ndb.order or self.ndb.routine
                heard = self.react(npcs.ADDRESSED, speaker, words) or self.react(
                    npcs.SAID, speaker, words
                )
                if not heard and not busy:
                    self.say(self.trade_text("unknown"))
                return
        super().at_heard(speaker, text, addressed=addressed)

    def show_offer(self):
        """Nennt die Waren mit Nummer und Preis."""
        if not self.wares:
            self.say(self.trade_text("nothing"))
            return
        self.say(self.trade_text("offer"))
        lines = "\n".join(
            f"  {number}. {handel.label(item)}, {self.price_text(item.price)}"
            for number, item in enumerate(self.wares, start=1)
        )
        self.location.msg_contents(lines)

    def show_purchases(self):
        """Nennt, was er kauft, mit dem Preis für normale Güte."""
        if not self.buys:
            self.say(self.trade_text("buys_nothing"))
            return
        self.say(self.trade_text("buying"))
        lines = "\n".join(
            f"  {regeln.MATERIALS[entry.material]}, {self.price_text(entry.price)}"
            for entry in self.buys
        )
        self.location.msg_contents(lines)

    def take_order(self, customer, item):
        """
        Nimmt eine Bestellung an, nennt den Preis und wartet auf das Geld.
        Hergestellt wird erst nach der Zahlung.

        Args:
            customer (Object): Der Gast.
            item (Ware): Die bestellte Ware aus dem Angebot.

        """
        steps, duration = handel.making(item)
        self.ndb.order = {
            "customer": customer,
            "item": item,
            "steps": steps,
            "index": 0,
            "interval": duration / max(len(steps), 1),
            "paid": False,
        }
        self.say(self.trade_text("price", item))
        self._later(handel.PAYMENT_WAIT, self._unpaid)

    def _later(self, seconds, func, *args):
        """Ruft etwas später; die Bestellung merkt sich den Zeitgeber."""
        task = delay(seconds, func, *args)
        if order := self.ndb.order:
            order["task"] = task
        return task

    def _unpaid(self):
        """Niemand hat gezahlt: Die Bestellung verfällt."""
        order = self.ndb.order
        if not self.pk or not order or order["paid"]:
            return
        customer = order["customer"]
        self.drop_order()
        if customer.pk and customer.location == self.location:
            self.say(self.trade_text("lapsed"))

    def _work(self):
        """
        Der nächste Schritt beim Herstellen, danach die Übergabe. Die Ware
        ist bezahlt: Geht der Gast inzwischen, macht der Händler sie fertig
        und hebt sie für ihn auf.
        """
        order = self.ndb.order
        if not self.pk or not order:
            return
        if order["index"] < len(order["steps"]):
            member, other = order["steps"][order["index"]]
            order["index"] += 1
            name = named(self, None)
            name = name[:1].upper() + name[1:]
            for watcher in self.location.contents:
                if watcher is self or not hasattr(watcher, "in_guild"):
                    continue
                exact = not self.guild or watcher.in_guild(self.guild)
                watcher.msg(f"{name} {member if exact else other}")
            self._later(order["interval"], self._work)
            return
        customer, item = order["customer"], order["item"]
        del self.ndb.order
        # die Ware liegt bis zur Übergabe beim Händler, nicht im Raum
        thing = spawn(item.prototype)[0]
        thing.location = self
        if not order["steps"]:
            # nichts herzustellen: Er holt die Ware hervor
            text = self.trade_texts.get("fetch") or self.TRADE_TEXTS["fetch"]
            self.do(text.replace("{ware}", named(thing, None, case="akk", definite=False)))
        if customer.pk and customer.location == self.location:
            self._hand_over(customer, thing, self.trade_text("handover", item, thing))
            return
        self.do(self.trade_text("aside", item, thing))
        kept = dict(self.db.kept or {})
        kept[customer.id] = [*kept.get(customer.id, []), thing]
        self.db.kept = kept

    def _hand_over(self, customer, thing, words):
        """
        Gibt dem Gast seine Ware.

        Args:
            customer (Object): Der Gast.
            thing (Object): Die Ware.
            words (str): Was der Händler dazu sagt.

        """
        self.say(words)
        thing.move_to(customer, quiet=True, move_type="give")
        name = named(self, None)
        name = name[:1].upper() + name[1:]
        customer.msg(f"{name} gibt dir {named(thing, customer, case='akk', definite=False)}.")
        self.location.msg_contents(
            f"{name} gibt {named(customer, None, case='dat')}"
            f" {named(thing, None, case='akk', definite=False)}.",
            exclude=[customer],
        )

    def _hand_over_kept(self, customer):
        """
        Gibt einem Gast, was er bezahlt und nicht abgeholt hat.

        Args:
            customer (Object): Der Gast.

        Returns:
            bool: Ob es etwas zu geben gab.

        """
        kept = dict(self.db.kept or {})
        things = [thing for thing in kept.pop(customer.id, []) if thing and thing.location == self]
        if not things:
            return False
        self.db.kept = kept
        for thing in things:
            words = self.trade_texts.get("kept") or self.TRADE_TEXTS["kept"]
            text = named(thing, None, case="akk")
            self._hand_over(customer, thing, words.replace("{ware}", text[:1].upper() + text[1:]))
        return True

    def drop_order(self):
        """
        Beendet die Bestellung. Hat der Gast schon gezahlt und die Ware noch
        nicht, bekommt er sein Geld zurück, wenn er da ist.
        """
        order = self.ndb.order
        if not order:
            return
        if task := order.get("task"):
            task.cancel()
        del self.ndb.order
        customer = order["customer"]
        if order["paid"] and customer.pk and customer.location == self.location:
            self._refund(customer, prototypes.LAPIS["key"], order["item"].price)

    def at_object_receive(self, moved_obj, source_location, move_type="move", **kwargs):
        """
        Evennia ruft das, wenn der Händler etwas bekommt. Geld vom Gast, den
        er gerade bedient, ist die Zahlung. Was er ankauft, bezahlt er.
        Alles andere gibt er zurück, wenn kein Auslöser es haben will. Das geschieht erst, nachdem `gib`
        seine Meldung gezeigt hat.

        Args:
            moved_obj (Object): Das Ding.
            source_location (Object): Woher es kommt.
            move_type (str): Die Art der Bewegung.
            **kwargs: Was Evennia durchreicht.

        """
        if move_type != "give":
            super().at_object_receive(moved_obj, source_location, move_type=move_type, **kwargs)
            return
        if isinstance(moved_obj, Money):
            # der Betrag jetzt: gleich verschmilzt das Geld mit der Kasse
            delay(0, self._paid, source_location, moved_obj.key, moved_obj.amount)
            return
        keys = moved_obj.tags.get(category="from_prototype", return_list=True)
        if self.react(npcs.RECEIVES, source_location, keys, later=True):
            return
        materials = moved_obj.tags.get(category=regeln.MATERIAL_CATEGORY, return_list=True)
        price = handel.offer_for(self.buys, materials, moved_obj.adjective)
        if price:
            delay(0, self._buy, source_location, moved_obj, price)
        else:
            delay(0, self._give_back, source_location, moved_obj)

    def _buy(self, seller, thing, price):
        """
        Kauft ein Ding: Es verschwindet, und der Verkäufer bekommt das Geld.

        Args:
            seller (Object): Wer es gegeben hat.
            thing (Object): Das Ding.
            price (int): Was der Händler dafür zahlt.

        """
        if not self.pk or not thing.pk or thing.location != self or not seller.pk:
            return
        thing.delete()
        # benannt, bevor es mit dem Geld des Verkäufers verschmilzt
        name = named(self, None)
        seller.msg(f"{name[:1].upper()}{name[1:]} gibt dir {self.price_text(price)}.")
        create_money(price, seller)

    def _give_back(self, giver, thing):
        """Gibt ein Ding zurück."""
        if not self.pk or not thing.pk or thing.location != self or not giver.pk:
            return
        name = named(self, None)
        thing.move_to(giver, quiet=True, move_type="give")
        giver.msg(
            f"{name[:1].upper()}{name[1:]} gibt dir {named(thing, giver, case='akk')} zurück."
        )

    def _refund(self, giver, currency, amount):
        """Gibt einen Betrag aus der Kasse zurück."""
        if amount < 1 or not giver.pk:
            return
        for pile in self.contents:
            if isinstance(pile, Money) and pile.key == currency:
                part = pile.split_off(min(amount, pile.amount))
                text = named(part, giver, case="akk")
                part.move_to(giver, quiet=True, move_type="give")
                name = named(self, None)
                giver.msg(f"{name[:1].upper()}{name[1:]} gibt dir {text} zurück.")
                return

    def _paid(self, giver, currency, amount):
        """
        Jemand hat dem Händler Geld gegeben.

        Args:
            giver (Object): Wer.
            currency (str): Der Name der Währung.
            amount (int): Der Betrag.

        """
        if not self.pk:
            return
        order = self.ndb.order
        if (
            not order
            or order["customer"] != giver
            or order["paid"]
            or currency != prototypes.LAPIS["key"]
        ):
            # kein Geld ohne offene Bestellung: alles zurück
            self._refund(giver, currency, amount)
            return
        item = order["item"]
        if amount < item.price:
            self.say(self.trade_text("short", item))
            self._refund(giver, currency, amount)
            return
        order["paid"] = True
        if task := order.get("task"):
            task.cancel()
        self._refund(giver, currency, amount - item.price)
        self._work()
