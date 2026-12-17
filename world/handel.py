"""
Handel: was ein Händler (`typeclasses/npcs.py`, Klasse `Merchant`) anbietet
und wie eine Bestellung gelesen wird. Gekauft wird im Gespräch, nicht mit
einem Befehl:

    sag zu wirt zeig mir dein angebot
    sag zu wirt will 2            (oder: sag zu wirt will eintopf)
    gib wirt 200 lapis

Der Händler nennt den Preis und wartet kurz auf das Geld. Erst nach der
Zahlung stellt er die Ware her oder holt sie hervor und gibt sie; zu viel
Gezahltes kommt zurück. Wer nicht zahlt, dessen Bestellung verfällt. Wer
gezahlt hat und geht, bevor die Ware fertig ist, bekommt sie, wenn er
zurückkommt und den Händler anspricht.

**Verkaufen** geht auch im Gespräch: Auf das Stichwort "ankauf" nennt ein
Händler, was er kauft und was er zahlt. Man gibt ihm die Ware (`gib
händler fell`); er zahlt oder gibt sie zurück. Was er kauft, steht in
seiner Klasse:

    class Kraemer(Merchant):
        buys = [ankauf("fell", 8), ankauf("leder", 15)]

Gekauft wird nach dem Rohstoff eines Dings (seiner Marke in der Gruppe
`crafting_material`, ein Schlüssel von `regeln.MATERIALS`), also auch der
Rest eines zerlegten Stücks. Erstklassiges bringt das Anderthalbfache,
Minderwertiges die Hälfte. Die Preise sind fest; was der Händler kauft,
verschwindet, und das Geld dafür entsteht neu. (Das größere Konzept mit
Weltkasse und Weltlager steht zurückgestellt in `docs/wirtschaft.md`.)

Das Angebot ist eine Liste von Waren in der Klasse des Händlers:

    class Wirt(Merchant):
        wares = [
            ware("GETRAENK", 30),
            ware("GEMUESEEINTOPF", 200, rezept="gemüseeintopf"),
            ware("NAHRUNG", 50, dauer=6, schritte=[
                "schneidet Brot auf.",
                ("belegt es mit Käse.", "macht etwas zurecht."),
            ]),
        ]

Eine Ware mit eigenen Schritten (`schritte`) zeigt diese, verteilt über
`dauer` Sekunden. Ein Schritt ist ein Satz ohne den Namen des Händlers,
oder ein Paar: was Mitglieder der Gilde des Händlers genau sehen und was
alle anderen sehen. Ohne eigene Schritte gelten die des Rezepts (`rezept`,
ein Name aus `world/rezepte.py`) mit dessen Dauer. Ohne beides holt der
Händler die Ware einfach hervor.

"""

from collections import namedtuple

from evennia.contrib.base_systems.german.grammar import strip_article

from world import prototypes, regeln

Ware = namedtuple("Ware", "prototype price recipe steps duration")
Purchase = namedtuple("Purchase", "material price")

# Das Wort, mit dem man bestellt: "will 3", "ich will den eintopf".
ORDER_WORD = "will"
# Das Stichwort, auf das ein Händler sein Angebot nennt.
OFFER_WORD = "angebot"
# Das Stichwort, auf das ein Händler nennt, was er kauft.
PURCHASE_WORD = "ankauf"
# So viele Sekunden wartet ein Händler auf das Geld.
PAYMENT_WAIT = 10


def ware(prototyp, preis, rezept=None, schritte=None, dauer=None):
    """
    Eine Ware im Angebot eines Händlers.

    Args:
        prototyp (str): Der Prototyp der Ware, etwa "GEMUESEEINTOPF".
        preis (int): Der Preis.
        rezept (str, optional): Der Name eines Rezepts; ohne eigene
            Schritte zeigt der Händler dessen Schritte.
        schritte (list, optional): Eigene Schritte: je ein Satz ohne den
            Namen des Händlers, oder ein Paar aus genauer und ungefährer
            Fassung.
        dauer (float, optional): Wie lange das Herstellen dauert; ohne
            Angabe die Dauer des Rezepts, sonst `regeln.CRAFT_DURATION`.

    Returns:
        Ware: Die Ware.

    """
    return Ware(prototyp, preis, rezept, tuple(schritte or ()), dauer)


def ankauf(rohstoff, preis):
    """
    Ein Rohstoff, den ein Händler kauft.

    Args:
        rohstoff (str): Ein Schlüssel von `regeln.MATERIALS`, etwa "fell".
        preis (int): Was er für ein Stück normaler Güte zahlt.

    Returns:
        Purchase: Der Eintrag.

    """
    return Purchase(rohstoff, preis)


def offer_for(buys, materials, adjective=None):
    """
    Was ein Händler für ein Ding zahlt.

    Args:
        buys (iterable): Was der Händler kauft.
        materials (iterable): Die Rohstoffe des Dings, seine Marken in der
            Gruppe `crafting_material`.
        adjective (str, optional): Die Eigenschaftswörter des Dings.

    Returns:
        int or None: Der Preis nach der Güte, oder None, wenn er so etwas
        nicht kauft.

    """
    materials = set(materials)
    for entry in buys:
        if entry.material in materials:
            return regeln.purchase_price(entry.price, adjective)
    return None


def label(item):
    """
    Wie eine Ware heißt.

    Args:
        item (Ware): Die Ware.

    Returns:
        str: Der Name aus ihrem Prototyp, etwa "Gemüseeintopf".

    """
    return getattr(prototypes, item.prototype)["key"]


def making(item):
    """
    Wie ein Händler eine Ware herstellt.

    Args:
        item (Ware): Die Ware.

    Returns:
        tuple: Die Schritte, je ein Paar aus genauer und ungefährer
        Fassung, und die Dauer in Sekunden. Ohne Schritte holt der Händler
        die Ware hervor; die Dauer ist dann 0.

    """
    from world import rezepte

    recipe = rezepte.RECIPES.get(item.recipe) if item.recipe else None
    if item.steps:
        steps = [(step, step) if isinstance(step, str) else tuple(step) for step in item.steps]
    elif recipe:
        steps = [(member, other) for _you, member, other in recipe.step_texts()]
    else:
        return [], 0
    duration = item.duration or (recipe.duration if recipe else regeln.CRAFT_DURATION)
    return steps, duration


def wanted(text):
    """
    Liest aus Gesagtem, was jemand bestellt.

    Args:
        text (str): Etwa "ich will den Eintopf" oder "will 3".

    Returns:
        str or None: Was nach dem Wort "will" steht, ohne Artikel und
        Satzzeichen am Ende ("Eintopf", "3"); None, wenn "will" fehlt oder
        nichts darauf folgt.

    """
    words = text.split()
    for index, word in enumerate(words):
        if word.strip(".,!?").lower() == ORDER_WORD:
            rest = strip_article(" ".join(words[index + 1 :]).strip(" .,!?"))
            return rest or None
    return None


def find(wares, wish):
    """
    Sucht im Angebot, was jemand bestellt hat: eine Nummer im Angebot,
    sonst der Name, erst ganz, dann sein Anfang, dann irgendeine Stelle.

    Args:
        wares (list): Das Angebot.
        wish (str): Die Bestellung, wie `wanted` sie liefert.

    Returns:
        Ware or None: Die Ware, wenn genau eine passt.

    """
    wish = wish.lower()
    if wish.isdecimal():
        index = int(wish) - 1
        return wares[index] if 0 <= index < len(wares) else None
    for fits in (str.__eq__, str.startswith, str.__contains__):
        found = [item for item in wares if fits(label(item).lower(), wish)]
        if found:
            return found[0] if len(found) == 1 else None
    return None
