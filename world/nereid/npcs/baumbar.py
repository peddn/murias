"""
NPCs der Baumbar.

Naldor, der Wirt, ist ein Gerüst: Auslöser, Texte, Angebot und Preise sind
einfache, sachliche Vorlagen; der Besitzer überschreibt sie. Wie Auslöser und
Abläufe geschrieben werden, steht in `world/npcs.py`, wie ein Angebot, in
`world/handel.py`.

"""

from typeclasses.npcs import Merchant
from world import regeln
from world.handel import buy, sell
from world.npcs import accepts, addressed, completes, enters, gives, lacks, quest_is, says


class Wirt(Merchant):
    """
    Naldor, der Wirt der Baumbar: verkauft einfache Speisen und Getränke
    und vergibt die Quest "keller" (`world/nereid/quests/baumbar.py`).
    """

    # ein Eigenname, ohne Artikel
    grammar = {}
    desc = "Naldor, der Wirt der Baumbar."
    # Köche sehen genau, was er beim Kochen tut
    guild = regeln.COOKS
    # Ware, Preis und wie er sie macht: den Eintopf nach dem Rezept der
    # Köche, das andere holt er hervor. Eigene Schritte: siehe
    # `world/handel.py`.
    wares = [
        sell("GETRAENK", 30),
        sell("BROT", 40),
        sell("GEMUESEEINTOPF", 200, recipe="gemüseeintopf"),
    ]
    triggers = [
        enters(steps=[says("Willkommen in der Baumbar.")]),
        # die Quest "keller": Wer zusagt, bekommt den Schlüssel zur Kellertür
        addressed(
            "helfe",
            "helfen",
            "ja",
            when=quest_is("keller", None),
            steps=[
                says("Danke. Hier ist der Schlüssel zur Kellertür."),
                gives("KELLERSCHLUESSEL"),
                accepts("keller"),
            ],
        ),
        # der Lohn, sobald die Riesenspinne besiegt ist
        addressed(
            "keller",
            "problem",
            "schädlinge",
            "spinne",
            "lohn",
            when=quest_is("keller", "done"),
            steps=[says("Die Spinne ist besiegt. Hier ist dein Lohn."), completes("keller")],
        ),
        # Ersatz für den Schlüssel: für jeden, der einmal zugesagt hat und
        # gerade keinen trägt, auch nach dem Abschluss
        addressed(
            "schlüssel",
            "schluessel",
            when=[quest_is("keller", "accepted", "done", "rewarded"), lacks("KELLERSCHLUESSEL")],
            steps=[says("Hier ist ein neuer Schlüssel zur Kellertür."), gives("KELLERSCHLUESSEL")],
        ),
        addressed(
            "schlüssel",
            "schluessel",
            when=quest_is("keller", "accepted", "done", "rewarded"),
            steps=[says("Du hast doch einen Schlüssel.")],
        ),
        addressed(
            "keller",
            "problem",
            "schädlinge",
            when=quest_is("keller", None),
            steps=[
                says("Im Keller unter der Baumbar machen sich Schädlinge breit."),
                says("Hilfst du mir?"),
            ],
        ),
        addressed(
            "keller",
            "problem",
            "schädlinge",
            when=quest_is("keller", "accepted"),
            steps=[says("Die Schädlinge sind noch da. Brauchst du einen Schlüssel?")],
        ),
        addressed(
            "keller",
            "problem",
            "schädlinge",
            steps=[says("Im Keller ist es ruhiger geworden. Den Schlüssel bekommst du weiter.")],
        ),
        addressed(steps=[says("Dazu weiß ich nichts.")]),
    ]


class Haendler(Merchant):
    """
    Ein Händler: verkauft einfaches Werkzeug und kauft Rohstoffe, beides zu
    festen Preisen. Was er führt und kauft und alle Preise sind Vorlagen.
    """

    grammar = {"gender": "m", "plural": "Händler"}
    desc = "Ein Händler. Er verkauft Werkzeug und kauft Rohstoffe."
    wares = [
        sell("AXT", 80),
        sell("SPITZHACKE", 80),
        sell("DOLCH", 60),
        sell("KOCHTOPF", 50),
        sell("KESSEL", 60),
        sell("NAEHNADEL", 30),
        sell("SCHMIEDEHAMMER", 70),
    ]
    buys = [
        buy("fell", 8),
        buy("leder", 15),
        buy("seide", 15),
        buy("chitin", 10),
        buy("holz", 6),
        buy("eisenerz", 8),
        buy("eisen", 20),
        buy("kraut", 6),
        buy("gemuese", 6),
        buy("edelstein", 100),
    ]
    triggers = [addressed(steps=[says("Dazu weiß ich nichts.")])]
