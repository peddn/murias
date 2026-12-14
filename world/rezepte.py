"""
Die Rezepte für das Herstellen, gebaut mit Evennias Contrib
`game_systems/crafting`.

Ein Rezept ist eine Klasse: Sie nennt ihr Verb (ein Schlüssel von
`regeln.CRAFTING`), die Zutaten, das Werkzeug, die Werkstatt und den
Prototyp des Erzeugnisses. Zutaten sind Dinge mit der Marke eines
Rohstoffs (`regeln.MATERIALS`) in der Gruppe `crafting_material`, Werkzeug
und Werkstätten Dinge mit einer Marke in der Gruppe `crafting_tool`
(`regeln.CRAFT_TOOLS`, `regeln.WORKSHOPS`). Das Contrib sucht sich aus
allem, was der Befehl ihm gibt, das Nötige heraus und verbraucht nur die
Zutaten des Rezepts.

Ein neues Rezept ist eine neue Klasse in dieser Datei; das Verb zeigt es
dann von selbst an. Alle Rezepte der eigenen Gilde sind von Anfang an
bekannt. Welche Rezepte es gibt und was sie brauchen, sind einfache
Vorlagen; der Besitzer überschreibt sie.

"""

from evennia.contrib.base_systems.german.german import named
from evennia.contrib.game_systems.crafting.crafting import (
    CraftingRecipe,
    CraftingValidationError,
)
from evennia.prototypes.spawner import spawn

from world import prototypes, regeln

# Alle Rezepte, Name zu Klasse, in der Reihenfolge dieser Datei.
RECIPES = {}


class Recipe(CraftingRecipe):
    """
    Die gemeinsame Rezeptklasse: deutsche Meldungen, eine Probe auf das
    Handwerk des Verbs und die Güte des Erzeugnisses nach ihrem Ausgang.

    Eine Unterklasse nennt:
        name (str): Der Name des Rezepts, kleingeschrieben.
        verb (str): Das Verb, ein Schlüssel von `regeln.CRAFTING`.
        ingredients (dict): Rohstoff (Schlüssel von `regeln.MATERIALS`) zu
            Anzahl.
        tools (tuple): Werkzeug, das man bei sich tragen muss, Schlüssel
            von `regeln.CRAFT_TOOLS`.
        workshops (tuple): Werkstätten, die im Raum stehen müssen,
            Schlüssel von `regeln.WORKSHOPS`.
        output_prototypes (list): Der Prototyp des Erzeugnisses.
        penalty (int): Abschlag auf die Probe für schwierige Rezepte.

    """

    name = ""
    verb = ""
    ingredients = {}
    tools = ()
    workshops = ()
    penalty = 0

    # Der Befehl übergibt alles, was die Figur trägt; verbraucht wird nur,
    # was das Rezept verlangt. Die Zutaten sind auch bei einem Patzer weg.
    exact_consumables = False
    exact_tools = False
    consume_on_fail = True

    def __init_subclass__(cls, **kwargs):
        """Übersetzt die Angaben des Rezepts für das Contrib und merkt es vor."""
        super().__init_subclass__(**kwargs)
        cls.consumable_tags = [tag for tag, count in cls.ingredients.items() for _ in range(count)]
        cls.consumable_names = [regeln.MATERIALS[tag] for tag in cls.consumable_tags]
        cls.tool_tags = [*cls.tools, *cls.workshops]
        cls.tool_names = [cls._tool_name(tag) for tag in cls.tool_tags]
        cls.output_names = [getattr(prototypes, key)["key"] for key in cls.output_prototypes]
        RECIPES[cls.name] = cls

    @staticmethod
    def _tool_name(tag):
        """Der Name eines Werkzeugs oder einer Werkstatt."""
        return regeln.CRAFT_TOOLS.get(tag) or regeln.WORKSHOPS[tag]

    @classmethod
    def label(cls):
        """
        Wie das Rezept in Listen heißt.

        Returns:
            str: Der Name des Erzeugnisses, etwa "Gemüseeintopf".

        """
        return cls.output_names[0]

    @classmethod
    def summary(cls):
        """
        Beschreibt das Rezept in einer Zeile.

        Returns:
            str: Etwa "Leder: 1× Fell; Werkstatt: Gerbbottich".

        """
        parts = [
            ", ".join(f"{count}× {regeln.MATERIALS[tag]}" for tag, count in cls.ingredients.items())
        ]
        if cls.tools:
            parts.append("Werkzeug: " + ", ".join(regeln.CRAFT_TOOLS[tag] for tag in cls.tools))
        if cls.workshops:
            parts.append("Werkstatt: " + ", ".join(regeln.WORKSHOPS[tag] for tag in cls.workshops))
        return f"{cls.label()}: " + "; ".join(parts)

    def __init__(self, crafter, *inputs, **kwargs):
        """
        Args:
            crafter (Object): Wer herstellt.
            *inputs (Object): Woraus das Rezept sich bedienen darf.
            **kwargs: Was das Contrib sonst mitgibt.

        """
        super().__init__(crafter, *inputs, **kwargs)
        # erst wahr, wenn alles Nötige da ist; vorher wird nichts verbraucht
        self.ready = False
        # der Ausgang der Probe, für den Befehl
        self.outcome = None

    def msg(self, message, **kwargs):
        """Schickt eine Meldung als gewöhnlichen Text an die Figur."""
        self.crafter.msg(message)

    def pre_craft(self, **kwargs):
        """
        Prüft, ob alles da ist, und nennt sonst alles, was fehlt. (Das
        Contrib selbst nennt höchstens das erste fehlende Stück und, wenn
        Überzähliges erlaubt ist, gar keines.)

        Raises:
            CraftingValidationError: Wenn etwas fehlt.

        """
        tool_tags, material_tags = [], []
        for obj in self.inputs:
            if tags := obj.tags.get(category=regeln.TOOL_CATEGORY, return_list=True):
                tool_tags.append(tags)
            elif tags := obj.tags.get(category=regeln.MATERIAL_CATEGORY, return_list=True):
                material_tags.append(tags)
        missing = [
            f"{count}× {regeln.MATERIALS[tag]}"
            for tag, count in regeln.missing_inputs(self.consumable_tags, material_tags)
        ] + [
            self._tool_name(tag) for tag, _count in regeln.missing_inputs(self.tool_tags, tool_tags)
        ]
        if missing:
            self.msg(f"Dafür fehlt dir noch: {', '.join(missing)}.")
            raise CraftingValidationError
        super().pre_craft(**kwargs)
        self.ready = True

    def do_craft(self, **kwargs):
        """
        Würfelt die Probe auf das Handwerk des Verbs und erzeugt das Stück
        in der Güte ihres Ausgangs: kritisch erstklassig, bei Erfolg normal,
        bei einem Fehlschlag minderwertig, bei einem Patzer nichts.

        Returns:
            list: Das Erzeugnis bei der Figur, oder eine leere Liste.

        """
        crafter = self.crafter
        rule = regeln.CRAFTING[self.verb]
        self.outcome = crafter.craft_test(rule["craft"], modifier=-self.penalty)
        if self.outcome == regeln.FUMBLE:
            self.msg("Es misslingt dir; die Zutaten sind verdorben.")
            return []
        quality = regeln.GATHER_QUALITY[self.outcome]
        products = spawn(*self.output_prototypes)
        for product in products:
            if quality:
                product.adjective = f"{quality} {product.adjective or ''}".strip()
                values = {
                    key: product.attributes.get(key)
                    for key in ("nutrition", "hydration", "restores", "effect")
                }
                for key, value in regeln.with_quality(values, quality).items():
                    product.attributes.add(key, value)
            product.location = crafter
        won = ", ".join(named(product, crafter, case="akk", definite=False) for product in products)
        if self.outcome == regeln.FAILURE:
            self.msg(f"Du {rule['you']}, aber es gerät dir schlecht: Du erhältst {won}.")
        else:
            self.msg(f"Du {rule['you']} und erhältst {won}.")
        return products

    def post_craft(self, craft_result, **kwargs):
        """
        Verbraucht die Zutaten, sobald die Probe gewürfelt ist, auch bei
        einem Patzer. Fehlte etwas, bleibt alles, wie es war. (Das Contrib
        ruft dies auch dann auf und hält in dem Fall alle Rohstoffe der
        Figur für Zutaten.)

        Args:
            craft_result (list): Was `do_craft` erzeugt hat.

        Returns:
            list: Dasselbe.

        """
        if self.ready:
            for obj in self.validated_consumables:
                obj.delete()
        return craft_result


def recipes_of(verb):
    """
    Nennt die Rezepte eines Verbs.

    Args:
        verb (str): Ein Schlüssel von `regeln.CRAFTING`.

    Returns:
        list: Die Rezeptklassen, in der Reihenfolge dieser Datei.

    """
    return [recipe for recipe in RECIPES.values() if recipe.verb == verb]


def find(recipes, text):
    """
    Sucht unter Rezepten das, was der Spieler meint: erst den ganzen Namen,
    dann den Anfang, dann irgendeine Stelle. Es zählen der Name des Rezepts
    und der des Erzeugnisses.

    Args:
        recipes (list): Die Rezeptklassen, unter denen gesucht wird.
        text (str): Die Eingabe.

    Returns:
        list: Die Treffer der ersten Stufe, die welche hat.

    """
    text = text.strip().lower()
    for fits in (str.__eq__, str.startswith, str.__contains__):
        found = [
            recipe
            for recipe in recipes
            if fits(recipe.name, text) or fits(recipe.label().lower(), text)
        ]
        if found:
            return found
    return []


class Leder(Recipe):
    """Fell zu Leder gerben."""

    name = "leder"
    verb = "gerbe"
    ingredients = {"fell": 1}
    workshops = ("gerbbottich",)
    output_prototypes = ["LEDER"]


class Kurzbogen(Recipe):
    """Einen Kurzbogen fertigen."""

    name = "kurzbogen"
    verb = "fertige"
    ingredients = {"holz": 2, "leder": 1}
    tools = ("jagdmesser",)
    output_prototypes = ["KURZBOGEN"]


class Lederwams(Recipe):
    """Ein Lederwams nähen."""

    name = "lederwams"
    verb = "nähe"
    ingredients = {"leder": 3}
    tools = ("naehnadel",)
    output_prototypes = ["LEDER_TORSO"]


class Eisen(Recipe):
    """Eisenerz zu Eisen schmelzen."""

    name = "eisen"
    verb = "schmelze"
    ingredients = {"eisenerz": 2}
    workshops = ("esse",)
    output_prototypes = ["EISEN"]


class Dolch(Recipe):
    """Einen Dolch schmieden."""

    name = "dolch"
    verb = "schmiede"
    ingredients = {"eisen": 1}
    tools = ("schmiedehammer",)
    workshops = ("esse",)
    output_prototypes = ["DOLCH"]


class Gemueseeintopf(Recipe):
    """Einen Gemüseeintopf kochen."""

    name = "gemüseeintopf"
    verb = "koche"
    ingredients = {"gemuese": 2}
    tools = ("kochtopf",)
    workshops = ("feuerstelle",)
    output_prototypes = ["GEMUESEEINTOPF"]


class Kraeutersuppe(Recipe):
    """Eine Kräutersuppe kochen; sie hält länger satt."""

    name = "kräutersuppe"
    verb = "koche"
    ingredients = {"gemuese": 1, "kraut": 1}
    tools = ("kochtopf",)
    workshops = ("feuerstelle",)
    output_prototypes = ["KRAEUTERSUPPE"]


class Heiltrank(Recipe):
    """Einen Heiltrank brauen."""

    name = "heiltrank"
    verb = "braue"
    ingredients = {"kraut": 2}
    tools = ("kessel",)
    output_prototypes = ["HEILTRANK"]
