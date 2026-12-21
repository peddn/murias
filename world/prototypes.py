"""
Prototypes

A prototype is a simple way to create individualized instances of a
given typeclass. It is dictionary with specific key names.

For example, you might have a Sword typeclass that implements everything a
Sword would need to do. The only difference between different individual Swords
would be their key, description and some Attributes. The Prototype system
allows to create a range of such Swords with only minor variations. Prototypes
can also inherit and combine together to form entire hierarchies (such as
giving all Sabres and all Broadswords some common properties). Note that bigger
variations, such as custom commands or functionality belong in a hierarchy of
typeclasses instead.

A prototype can either be a dictionary placed into a global variable in a
python module (a 'module-prototype') or stored in the database as a dict on a
special Script (a db-prototype). The former can be created just by adding dicts
to modules Evennia looks at for prototypes, the latter is easiest created
in-game via the `olc` command/menu.

Prototypes are read and used to create new objects with the `spawn` command
or directly via `evennia.spawn` or the full path `evennia.prototypes.spawner.spawn`.

A prototype dictionary have the following keywords:

Possible keywords are:
- `prototype_key` - the name of the prototype. This is required for db-prototypes,
  for module-prototypes, the global variable name of the dict is used instead
- `prototype_parent` - string pointing to parent prototype if any. Prototype inherits
  in a similar way as classes, with children overriding values in their parents.
- `key` - string, the main object identifier.
- `typeclass` - string, if not set, will use `settings.BASE_OBJECT_TYPECLASS`.
- `location` - this should be a valid object or #dbref.
- `home` - valid object or #dbref.
- `destination` - only valid for exits (object or #dbref).
- `permissions` - string or list of permission strings.
- `locks` - a lock-string to use for the spawned object.
- `aliases` - string or list of strings.
- `attrs` - Attributes, expressed as a list of tuples on the form `(attrname, value)`,
  `(attrname, value, category)`, or `(attrname, value, category, locks)`. If using one
   of the shorter forms, defaults are used for the rest.
- `tags` - Tags, as a list of tuples `(tag,)`, `(tag, category)` or `(tag, category, data)`.
-  Any other keywords are interpreted as Attributes with no category or lock.
   These will internally be added to `attrs` (equivalent to `(attrname, value)`.

See the `spawn` command and `evennia.prototypes.spawner.spawn` for more info.

"""

## example of module-based prototypes using
## the variable name as `prototype_key` and
## simple Attributes

# from random import randint
#
# GOBLIN = {
# "key": "goblin grunt",
# "health": lambda: randint(20,30),
# "resists": ["cold", "poison"],
# "attacks": ["fists"],
# "weaknesses": ["fire", "light"],
# "tags": = [("greenskin", "monster"), ("humanoid", "monster")]
# }
#
# GOBLIN_WIZARD = {
# "prototype_parent": "GOBLIN",
# "key": "goblin wizard",
# "spells": ["fire ball", "lighting bolt"]
# }
#
# GOBLIN_ARCHER = {
# "prototype_parent": "GOBLIN",
# "key": "goblin archer",
# "attacks": ["short bow"]
# }
#
# This is an example of a prototype without a prototype
# (nor key) of its own, so it should normally only be
# used as a mix-in, as in the example of the goblin
# archwizard below.
# ARCHWIZARD_MIXIN = {
# "attacks": ["archwizard staff"],
# "spells": ["greater fire ball", "greater lighting"]
# }
#
# GOBLIN_ARCHWIZARD = {
# "key": "goblin archwizard",
# "prototype_parent" : ("GOBLIN_WIZARD", "ARCHWIZARD_MIXIN")
# }

# ----------------------------------------------------------------------
# Ausrüstung von murias
#
# Ein Builder erzeugt ein Stück mit `spawn KURZSCHWERT`. Die Werte
# (Schaden, Hände, Rüstungspunkte, Last) folgen dem SRD. `gender` und
# `plural` sind die Grammatik des Namens für das Contrib `german`.
# `material` ist der Rohstoff, zu dem das Stück als Rest wird (ohne Angabe
# Eisen), `ruined_adjective` das Wort, das der Rest davor bekommt.
# ----------------------------------------------------------------------


from world import regeln


def _weapon(key, gender, plural, damage, hands=1, enc=1, skill="close", material="eisen", **more):
    """Baut den Prototyp einer Waffe."""
    return {
        "material": material,
        "ruined_adjective": "zerbrochen",
        "typeclass": "typeclasses.gear.Weapon",
        "key": key,
        "gender": gender,
        "plural": plural,
        "damage": damage,
        "slots_needed": hands,
        "encumbrance": enc,
        "skill": skill,
        **more,
    }


def _shield(adjective, damage, enc):
    """Baut den Prototyp eines Schilds."""
    return _weapon(
        "Schild",
        "m",
        "Schilde",
        damage,
        enc=enc,
        material="holz",
        ruined_adjective="gespalten",
        typeclass="typeclasses.gear.Shield",
        adjective=adjective,
    )


def _armour(key, gender, plural, zone, points, enc, material="eisen", ruined="zerrissen"):
    """Baut den Prototyp eines Rüstungsteils für eine Zone."""
    return {
        "material": material,
        "ruined_adjective": ruined,
        "typeclass": "typeclasses.gear.Armour",
        "key": key,
        "gender": gender,
        "plural": plural,
        "slot_type": zone,
        "armour_points": points,
        "encumbrance": enc,
    }


# Nahkampf, einhändig
DOLCH = _weapon("Dolch", "m", "Dolche", "1W4+1", enc=0, tags=[("jagdmesser", "crafting_tool")])
KEULE = _weapon("Keule", "f", "Keulen", "1W6", material="holz")
KURZSCHWERT = _weapon("Kurzschwert", "n", "Kurzschwerter", "1W6")
KURZSPEER = _weapon("Kurzspeer", "m", "Kurzspeere", "1W6", enc=2, material="holz")
LANGSCHWERT = _weapon("Langschwert", "n", "Langschwerter", "1W8", enc=2)
KRUMMSCHWERT = _weapon("Krummschwert", "n", "Krummschwerter", "1W8", enc=2)
STREITAXT = _weapon("Streitaxt", "f", "Streitäxte", "1W8", enc=2, tags=[("axt", "crafting_tool")])

# Nahkampf, zweihändig
KAMPFSTAB = _weapon("Kampfstab", "m", "Kampfstäbe", "1W8", hands=2, enc=2, material="holz")
LANGSPEER = _weapon("Langspeer", "m", "Langspeere", "1W8", hands=2, enc=2, material="holz")
HELLEBARDE = _weapon("Hellebarde", "f", "Hellebarden", "1W8", hands=2, enc=3)
ZWEIHAENDER = _weapon("Zweihänder", "m", "Zweihänder", "2W8", hands=2, enc=4)

# Fernkampf
SCHLEUDER = _weapon(
    "Schleuder",
    "f",
    "Schleudern",
    "1W6",
    enc=0,
    skill="ranged",
    material="leder",
    ruined_adjective="zerrissen",
)
KURZBOGEN = _weapon("Kurzbogen", "m", "Kurzbögen", "1W8", hands=2, skill="ranged", material="holz")
LANGBOGEN = _weapon("Langbogen", "m", "Langbögen", "1W10", hands=2, skill="ranged", material="holz")

# Schilde
KLEINER_SCHILD = _shield("klein", "1W4", 1)
MITTLERER_SCHILD = _shield("mittler", "1W6", 2)
GROSSER_SCHILD = _shield("groß", "1W8", 3)

# ----------------------------------------------------------------------
# Rüstungsteile. Ein Teil gehört zu einer Stufe (`regeln.ARMOUR_GRADES`:
# STOFF 1, LEDER 2, RING 3, SCHUPPEN 4, KETTEN 5, PLATTEN 6) und schützt
# eine Zone (`regeln.ZONES`: kopf, torso, arme, beine). Stufe und Zone
# bestimmen die Werte; Name und Beschreibung sind frei.
#
# Je Stufe und Zone gibt es das gewöhnliche Stück, dessen Prototyp
# <STUFE>_<ZONE> heißt, etwa LEDER_BEINE. Das tragen die Startausrüstung
# und die Gegner; diese 24 müssen bleiben.
#
# Weitere Stücke mit denselben Werten bekommen einen eigenen Namen für den
# Prototyp (Großbuchstaben, Ziffern, Unterstrich) und stehen einfach als
# weitere Zeile da:
#
#     "REITHOSE": ("LEDER", "beine", "Reithose", "f", "Reithosen", "…"),
#
# Je Zeile: Prototyp, dann Stufe, Zone, Name, Geschlecht (m, f, n),
# Mehrzahl und Beschreibung. Ein Builder erzeugt ein Stück mit
# `spawn REITHOSE`.
#
# Namen und Beschreibungen hier hat Claude geschrieben, ausnahmsweise und
# mit Erlaubnis des Besitzers (09.12.2026); er kann sie jederzeit ersetzen.
# ----------------------------------------------------------------------

_ARMOUR_PIECES = {
    # Stoff
    "STOFF_KOPF": (
        "STOFF",
        "kopf",
        "Stoffkappe",
        "f",
        "Stoffkappen",
        "Eine schlichte Kappe aus dickem, gestepptem Stoff. Sie hält die Ohren warm und"
        " dämpft einen leichten Schlag.",
    ),
    "STOFF_TORSO": (
        "STOFF",
        "torso",
        "Wams",
        "n",
        "Wämser",
        "Ein Wams aus mehreren Lagen grobem Leinen, an den Schultern verstärkt und vorn"
        " geschnürt.",
    ),
    "STOFF_ARME": (
        "STOFF",
        "arme",
        "Armwickel",
        "m",
        "Armwickel",
        "Lange Stoffbahnen, fest um die Unterarme gewickelt und am Handgelenk verknotet.",
    ),
    "STOFF_BEINE": (
        "STOFF",
        "beine",
        "Stoffhose",
        "f",
        "Stoffhosen",
        "Eine weite Hose aus derbem Tuch, an den Knien mit aufgenähten Flicken gepolstert.",
    ),
    # Leder
    "LEDER_KOPF": (
        "LEDER",
        "kopf",
        "Lederkappe",
        "f",
        "Lederkappen",
        "Eine eng anliegende Kappe aus gehärtetem Leder mit einem Riemen unter dem Kinn.",
    ),
    "LEDER_TORSO": (
        "LEDER",
        "torso",
        "Lederwams",
        "n",
        "Lederwämser",
        "Ein Wams aus dickem, dunklem Leder. Die Nähte sind doppelt gesetzt, an den Seiten"
        " wird es mit Riemen geschlossen.",
    ),
    "LEDER_ARME": (
        "LEDER",
        "arme",
        "Lederarmzeug",
        "n",
        "Lederarmzeuge",
        "Zwei Röhren aus steifem Leder, die vom Handgelenk bis über den Ellbogen reichen"
        " und geschnürt werden.",
    ),
    "LEDER_BEINE": (
        "LEDER",
        "beine",
        "Lederhose",
        "f",
        "Lederhosen",
        "Eine Hose aus zähem Leder, an den Oberschenkeln doppelt gelegt. Sie knarzt bei"
        " jedem Schritt.",
    ),
    # Ringpanzer
    "RING_KOPF": (
        "RING",
        "kopf",
        "Ringhaube",
        "f",
        "Ringhauben",
        "Eine Haube aus Leder, dicht mit flachen Eisenringen benäht. Sie fällt bis auf die"
        " Schultern.",
    ),
    "RING_TORSO": (
        "RING",
        "torso",
        "Ringpanzer",
        "m",
        "Ringpanzer",
        "Ein Lederkoller, auf den Reihe um Reihe eiserne Ringe genäht sind. Er ist schwerer,"
        " als er aussieht.",
    ),
    "RING_ARME": (
        "RING",
        "arme",
        "Ringarmzeug",
        "n",
        "Ringarmzeuge",
        "Lederne Ärmel mit aufgenähten Eisenringen, die Arm und Ellbogen decken.",
    ),
    "RING_BEINE": (
        "RING",
        "beine",
        "Ringhose",
        "f",
        "Ringhosen",
        "Eine Lederhose, vorn und an den Seiten mit Eisenringen besetzt. Hinten ist sie"
        " schlicht, damit man darin sitzen kann.",
    ),
    # Schuppenpanzer
    "SCHUPPEN_KOPF": (
        "SCHUPPEN",
        "kopf",
        "Schuppenhaube",
        "f",
        "Schuppenhauben",
        "Eine Haube aus überlappenden Eisenschuppen, die wie Dachziegel übereinanderliegen.",
    ),
    "SCHUPPEN_TORSO": (
        "SCHUPPEN",
        "torso",
        "Schuppenpanzer",
        "m",
        "Schuppenpanzer",
        "Ein Panzer aus handtellergroßen Eisenschuppen auf einem ledernen Untergrund. Bei"
        " jeder Bewegung klappern die Schuppen leise.",
    ),
    "SCHUPPEN_ARME": (
        "SCHUPPEN",
        "arme",
        "Schuppenarmzeug",
        "n",
        "Schuppenarmzeuge",
        "Armschützer aus kleinen, dicht gesetzten Eisenschuppen, mit Riemen am Oberarm"
        " befestigt.",
    ),
    "SCHUPPEN_BEINE": (
        "SCHUPPEN",
        "beine",
        "Schuppenschurz",
        "m",
        "Schuppenschurze",
        "Ein langer, geschlitzter Schurz aus Eisenschuppen, der Hüfte und Oberschenkel" " bedeckt.",
    ),
    # Kettenhemd
    "KETTEN_KOPF": (
        "KETTEN",
        "kopf",
        "Kettenhaube",
        "f",
        "Kettenhauben",
        "Eine Haube aus feinem Kettengeflecht, die Kopf, Hals und Nacken umschließt.",
    ),
    "KETTEN_TORSO": (
        "KETTEN",
        "torso",
        "Kettenhemd",
        "n",
        "Kettenhemden",
        "Ein Hemd aus tausenden ineinandergreifender Eisenringe. Es liegt kühl und schwer"
        " auf den Schultern.",
    ),
    "KETTEN_ARME": (
        "KETTEN",
        "arme",
        "Kettenarmzeug",
        "n",
        "Kettenarmzeuge",
        "Ärmel aus Kettengeflecht, die an den Handgelenken eng zulaufen.",
    ),
    "KETTEN_BEINE": (
        "KETTEN",
        "beine",
        "Kettenhose",
        "f",
        "Kettenhosen",
        "Beinlinge aus Kettengeflecht, an einem breiten Gürtel aufgehängt.",
    ),
    # Plattenpanzer
    "PLATTEN_KOPF": (
        "PLATTEN",
        "kopf",
        "Eisenhelm",
        "m",
        "Eisenhelme",
        "Ein Helm, aus einem Stück Eisen getrieben, mit Nasenschutz und gepolstertem Rand.",
    ),
    "PLATTEN_TORSO": (
        "PLATTEN",
        "torso",
        "Brustplatte",
        "f",
        "Brustplatten",
        "Eine gewölbte Platte aus geschmiedetem Eisen für Brust und Rücken, an den Seiten"
        " verschnallt.",
    ),
    "PLATTEN_ARME": (
        "PLATTEN",
        "arme",
        "Plattenarmzeug",
        "n",
        "Plattenarmzeuge",
        "Eiserne Schienen für Ober- und Unterarm, am Ellbogen durch ein Gelenk verbunden.",
    ),
    "PLATTEN_BEINE": (
        "PLATTEN",
        "beine",
        "Plattenbeinzeug",
        "n",
        "Plattenbeinzeuge",
        "Eiserne Schienen für Schenkel und Schienbein mit einer Kachel vor dem Knie.",
    ),
}

# Je Stufe: Rohstoff, das Wort für den unbrauchbaren Rest und die Last der
# vollen Rüstung nach dem Regelwerk. Die Last eines Teils ist sein Anteil
# daran nach der Größe seiner Zone; sie wird noch nicht ausgewertet.
_ARMOUR_GRADES = {
    "STOFF": ("stoff", "zerrissen", 1),
    "LEDER": ("leder", "zerfetzt", 3),
    "RING": ("eisen", "zerrissen", 5),
    "SCHUPPEN": ("eisen", "zerrissen", 7),
    "KETTEN": ("eisen", "zerrissen", 8),
    "PLATTEN": ("eisen", "zerbeult", 12),
}


def _armour_piece(grade, zone, key, gender, plural, desc):
    """
    Baut den Prototyp eines Rüstungsteils aus einer Zeile von
    `_ARMOUR_PIECES`. Die Werte kommen aus Stufe und Zone, Name und
    Beschreibung aus der Zeile.
    """
    material, ruined, enc = _ARMOUR_GRADES[grade]
    share = dict(regeln.ZONE_CHANCES)[zone]
    prototype = _armour(
        key,
        gender,
        plural,
        zone,
        regeln.ARMOUR_GRADES[grade],
        round(enc * share / 100),
        material,
        ruined,
    )
    return {**prototype, "desc": desc}


for _name, _piece in _ARMOUR_PIECES.items():
    globals()[_name] = _armour_piece(*_piece)

# ----------------------------------------------------------------------
# Kleidung und Schmuck (`typeclasses.gear.Clothing`): schützen nicht und
# werden zusätzlich zur Rüstung getragen, an eigenen Plätzen
# (`regeln.WEAR_SLOTS`). Eine neue Figur beginnt mit einem Kittel. Namen und Beschreibungen sind einfache, sachliche Texte; der
# Besitzer überschreibt sie.
# ----------------------------------------------------------------------


def _clothing(key, gender, plural, zone, desc):
    """Baut den Prototyp eines Kleidungsstücks für eine Zone."""
    return {
        "typeclass": "typeclasses.gear.Clothing",
        "key": key,
        "gender": gender,
        "plural": plural,
        "slot_type": f"{regeln.CLOTHING_PREFIX}{zone}",
        "material": "stoff",
        "ruined_adjective": "zerrissen",
        "desc": desc,
    }


def _jewellery(key, gender, plural, place, desc, material="eisen", ruined="zerbrochen"):
    """Baut den Prototyp eines Schmuckstücks für Hals, Finger oder Handgelenk."""
    return {
        "typeclass": "typeclasses.gear.Clothing",
        "key": key,
        "gender": gender,
        "plural": plural,
        "slot_type": place,
        "material": material,
        "ruined_adjective": ruined,
        "desc": desc,
    }


# Am Torso lassen sich zwei Kleidungsstücke tragen, etwa Kittel und Jacke.
KITTEL = _clothing("Kittel", "m", "Kittel", "torso", "Ein einfacher Kittel aus Stoff. Kleidung.")
JACKE = _clothing("Jacke", "f", "Jacken", "torso", "Eine einfache Jacke aus Stoff. Kleidung.")
HOSE = _clothing("Hose", "f", "Hosen", "beine", "Eine einfache Hose aus Stoff. Kleidung.")
MUETZE = _clothing("Mütze", "f", "Mützen", "kopf", "Eine einfache Mütze aus Stoff. Kleidung.")
# Schmuck: bis zu zwei Ringe, zwei Bänder am Handgelenk, eines um den Hals.
RING = _jewellery("Ring", "m", "Ringe", "finger", "Ein einfacher Ring aus Eisen. Schmuck.")
ARMBAND = _jewellery(
    "Armband",
    "n",
    "Armbänder",
    "handgelenk",
    "Ein einfaches Armband aus Stoff. Schmuck.",
    material="stoff",
    ruined="zerrissen",
)
HALSBAND = _jewellery(
    "Halsband",
    "n",
    "Halsbänder",
    "hals",
    "Ein einfaches Halsband aus Stoff. Schmuck.",
    material="stoff",
    ruined="zerrissen",
)

# ----------------------------------------------------------------------
# Beute, die Gegner zusätzlich zu ihrer Ausrüstung hinterlassen. Die
# Beschreibungen (`desc`) hier und im nächsten Abschnitt sind einfache,
# sachliche Texte; der Besitzer überschreibt sie. Der Zusatz "Rohstoff: …"
# sollte stehen bleiben, er sagt dem Spieler, wozu das Ding taugt.
# ----------------------------------------------------------------------

# Geld (`typeclasses/money.py`): ein Haufen mit Betrag, der mit anderem
# Geld am selben Ort verschmilzt und sich mit einer Zahl teilen lässt
# (`gib wirt 250 lapis`). Die Währung heißt vorerst Lapis (Entscheidung
# des Besitzers, 14.12.2026).
LAPIS = {
    "typeclass": "typeclasses.money.Money",
    "key": "Lapis",
    "gender": "m",
    "plural": "Lapis",
    "desc": "Lapis. Damit wird bezahlt.",
    "amount": 1,
}

EDELSTEIN = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Edelstein",
    "gender": "m",
    "plural": "Edelsteine",
    "desc": "Ein kleiner Edelstein. Händler kaufen ihn.",
    "tags": [("edelstein", "crafting_material")],
}

# Lohn von Naldors Quest; bisher ohne Wirkung.
BALSAMICO = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Balsamico",
    "gender": "m",
    "plural": "Balsamicos",
    "adjective": "edl",
    "desc": "Eine Flasche edler Balsamico.",
}

# ----------------------------------------------------------------------
# Was sich aus Leichen gewinnen lässt (`verwerte`). Je nach Ausgang der
# Probe bekommt das Stück noch ein Eigenschaftswort davor ("makellos",
# "zerschnitten").
# ----------------------------------------------------------------------

RATTENFELL = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Rattenfell",
    "gender": "n",
    "plural": "Rattenfelle",
    "desc": "Das abgezogene Fell einer Ratte. Rohstoff: Fell.",
    "tags": [("fell", "crafting_material")],
}

FLEDERMAUSFLUEGEL = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Fledermausflügel",
    "gender": "m",
    "plural": "Fledermausflügel",
    "desc": "Ein ledriger Flügel einer Fledermaus. Rohstoff: Fell.",
    "tags": [("fell", "crafting_material")],
}

HASENFELL = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Hasenfell",
    "gender": "n",
    "plural": "Hasenfelle",
    "desc": "Das abgezogene Fell eines Hasen. Rohstoff: Fell.",
    "tags": [("fell", "crafting_material")],
}

WILDSCHWEINFELL = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Wildschweinfell",
    "gender": "n",
    "plural": "Wildschweinfelle",
    "desc": "Das abgezogene Fell eines Wildschweins. Rohstoff: Fell.",
    "tags": [("fell", "crafting_material")],
}

CHITINPLATTE = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Chitinplatte",
    "gender": "f",
    "plural": "Chitinplatten",
    "desc": "Eine harte Platte aus einem Chitinpanzer. Rohstoff: Chitin.",
    "tags": [("chitin", "crafting_material")],
}

SPINNENSEIDE = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Spinnenseide",
    "gender": "f",
    "plural": "Spinnenseiden",
    "desc": "Ein Bündel Spinnenseide. Rohstoff: Seide.",
    "tags": [("seide", "crafting_material")],
}

# ----------------------------------------------------------------------
# Werkzeug für die Sammelbefehle (`regeln.GATHERING`): Die Marke in der
# Gruppe `crafting_tool` macht ein Ding zum Werkzeug, wie das `jagdmesser`
# am Dolch; auch die Streitaxt trägt `axt`. Axt und Spitzhacke taugen auch
# als Waffe; die Werte sind vorläufig.
# ----------------------------------------------------------------------

AXT = _weapon("Axt", "f", "Äxte", "1W6", tags=[("axt", "crafting_tool")])
SPITZHACKE = _weapon(
    "Spitzhacke", "f", "Spitzhacken", "1W6", tags=[("spitzhacke", "crafting_tool")]
)

# ----------------------------------------------------------------------
# Vorkommen und was sie beim Sammeln hergeben (`typeclasses/deposits.py`).
# Ein Vorkommen hat eine Art (`kind`, ein Schlüssel von
# `world.vorkommen.ARTEN`, wo auch die Sätze der Art stehen), die Gilden,
# die es sehen und sammeln dürfen (`guilds`), und den Prototyp seines
# Ertrags (`yields`). Ins Spiel kommt es über einen Bestand im
# Karteneditor. Namen und Beschreibungen sind einfache, sachliche Texte,
# je Sammelverb einer; der Besitzer überschreibt sie. Je nach Ausgang der
# Probe bekommt der Ertrag ein Eigenschaftswort davor ("erstklassig",
# "minderwertig").
# ----------------------------------------------------------------------


def _vorkommen(key, kind, guilds, yields, desc, gender="n", plural=None, amount=1):
    """Baut den Prototyp eines Vorkommens; ohne Gilden ist es frei für alle."""
    return {
        "typeclass": "typeclasses.deposits.Deposit",
        "key": key,
        "gender": gender,
        "plural": plural or key,
        "desc": desc,
        "kind": kind,
        "guilds": guilds,
        "yields": yields,
        "amount": amount,
    }


def _ertrag(key, gender, plural, material, desc):
    """Baut den Prototyp eines Ertrags; er ist Zutat für das Herstellen."""
    return {
        "typeclass": "typeclasses.objects.Object",
        "key": key,
        "gender": gender,
        "plural": plural,
        "desc": f"{desc} Rohstoff: {regeln.MATERIALS[material]}.",
        "tags": [(material, "crafting_material")],
    }


HOLZVORKOMMEN = _vorkommen(
    "Holzvorkommen", "holz", ["jäger"], "HOLZ", "Holz, das sich mit einer Axt schlagen lässt."
)
ERZVORKOMMEN = _vorkommen(
    "Erzvorkommen",
    "erz",
    ["schmiede"],
    "EISENERZ",
    "Erzhaltiges Gestein, das sich mit einer Spitzhacke abbauen lässt.",
)
KRAEUTERVORKOMMEN = _vorkommen(
    "Kräutervorkommen", "kraut", ["alchemisten"], "KRAUT", "Kräuter, die sich pflücken lassen."
)
GEMUESEVORKOMMEN = _vorkommen(
    "Gemüsevorkommen", "gemuese", ["köche"], "GEMUESE", "Gemüse, das sich ernten lässt."
)

# Freie Nahrung in der Wildnis (Entscheidung des Besitzers, 20.12.2026):
# Beerenbüsche und Pilze gehören keiner Gilde; jeder sammelt sie mit
# `sammle`. Wo und wie viele wachsen, steht in `world/nereid/bestaende.py`.
BEERENBUSCH = _vorkommen(
    "Beerenbusch",
    "beeren",
    [],
    "BEERE",
    "Ein Busch mit reifen Beeren. Sie lassen sich sammeln.",
    gender="m",
    plural="Beerenbüsche",
    amount=3,
)
PILZE = _vorkommen(
    "Pilze", "pilze", [], "PILZ", "Essbare Pilze. Sie lassen sich sammeln.", amount=2
)

BEERE = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Beere",
    "gender": "f",
    "plural": "Beeren",
    "desc": "Eine Beere. Stillt etwas Hunger.",
    "nutrition": 6,
}
PILZ = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Pilz",
    "gender": "m",
    "plural": "Pilze",
    "desc": "Ein essbarer Pilz. Stillt etwas Hunger.",
    "nutrition": 10,
}

HOLZ = _ertrag("Holz", "n", "Hölzer", "holz", "Ein Stück Holz.")
EISENERZ = _ertrag("Eisenerz", "n", "Eisenerze", "eisenerz", "Ein Brocken Eisenerz.")
KRAUT = _ertrag("Kraut", "n", "Kräuter", "kraut", "Ein Bund Kräuter.")
GEMUESE = _ertrag("Gemüse", "n", "Gemüse", "gemuese", "Ein Stück Gemüse.")

# ----------------------------------------------------------------------
# Herstellen (`world/rezepte.py`, `commands/herstellen.py`): Rohstoffe,
# die erst durch ein Handwerk entstehen, dazu Werkzeug und Werkstätten.
# Werkzeug trägt man bei sich, eine Werkstatt steht im Raum und lässt sich
# nicht mitnehmen; beides erkennt das Rezept an der Marke in der Gruppe
# `crafting_tool` (Namen in `regeln.CRAFT_TOOLS` und `regeln.WORKSHOPS`).
# Vorerst nur mit `spawn` oder als festes Ding im Karteneditor. Namen und
# Beschreibungen sind einfache, sachliche Texte; der Besitzer überschreibt
# sie.
# ----------------------------------------------------------------------

LEDER = _ertrag("Leder", "n", "Leder", "leder", "Ein Stück gegerbtes Leder.")
EISEN = _ertrag("Eisenbarren", "m", "Eisenbarren", "eisen", "Ein Barren Eisen.")


def _werkzeug(key, gender, plural, tag, desc, **more):
    """Baut den Prototyp eines Werkzeugs zum Herstellen."""
    return {
        "typeclass": "typeclasses.objects.Object",
        "key": key,
        "gender": gender,
        "plural": plural,
        "desc": desc,
        "tags": [(tag, "crafting_tool")],
        **more,
    }


def _werkstatt(key, gender, plural, tag, desc):
    """Baut den Prototyp einer Werkstatt; sie steht fest im Raum."""
    return _werkzeug(key, gender, plural, tag, desc, locks="get:false()")


KOCHTOPF = _werkzeug("Kochtopf", "m", "Kochtöpfe", "kochtopf", "Ein Kochtopf. Werkzeug zum Kochen.")
KESSEL = _werkzeug("Kessel", "m", "Kessel", "kessel", "Ein Kessel. Werkzeug zum Brauen.")
NAEHNADEL = _werkzeug(
    "Nähnadel", "f", "Nähnadeln", "naehnadel", "Eine Nähnadel. Werkzeug zum Nähen."
)
SCHMIEDEHAMMER = _werkzeug(
    "Schmiedehammer",
    "m",
    "Schmiedehämmer",
    "schmiedehammer",
    "Ein Schmiedehammer. Werkzeug zum Schmieden.",
)

FEUERSTELLE = _werkstatt(
    "Feuerstelle", "f", "Feuerstellen", "feuerstelle", "Eine Feuerstelle. Hier lässt sich kochen."
)
ESSE = _werkstatt(
    "Esse", "f", "Essen", "esse", "Eine Esse. Hier lässt sich Erz schmelzen und Eisen schmieden."
)
GERBBOTTICH = _werkstatt(
    "Gerbbottich",
    "m",
    "Gerbbottiche",
    "gerbbottich",
    "Ein Gerbbottich. Hier lässt sich Fell gerben.",
)

# ----------------------------------------------------------------------
# Essen und Trinken (`iss`, `trink`). Essbar ist, was `nutrition` hat,
# trinkbar, was `hydration` hat: wie viel es Hunger oder Durst stillt (ein
# Vorrat reicht von 0 bis 100, `regeln.NEED_MAX`; 0 stillt nichts, geht
# aber immer). `restores` gibt sofort Punkte zurück, `effect` eine Wirkung
# für eine Weile (Aufbau in `regeln.py` bei EFFECT_SLOTS). Namen,
# Beschreibungen und Zahlen sind einfache Vorlagen; der Besitzer
# überschreibt sie.
# ----------------------------------------------------------------------

NAHRUNG = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Nahrung",
    "gender": "f",
    "plural": "Nahrung",
    "desc": "Eine einfache Mahlzeit. Stillt Hunger.",
    "nutrition": 40,
}

KRAFTMAHLZEIT = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Kraftmahlzeit",
    "gender": "f",
    "plural": "Kraftmahlzeiten",
    "desc": "Eine nahrhafte Mahlzeit. Stillt Hunger, stärkt eine Stunde lang (Stärke +1) und"
    " lässt den Hunger in dieser Zeit halb so schnell wachsen.",
    "nutrition": 40,
    "effect": {"name": "gestärkt", "duration": 3600, "stats": {"str": 1}, "needs": {"food": 0.5}},
}

# Was die Köche herstellen (`koche`). Je nach Güte ändern sich Sättigung
# und Dauer der Wirkung (`regeln.with_quality`); die Beschreibung nennt
# deshalb keine Zahlen.
GEMUESEEINTOPF = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Gemüseeintopf",
    "gender": "m",
    "plural": "Gemüseeintöpfe",
    "desc": "Ein Eintopf aus Gemüse. Stillt Hunger.",
    "nutrition": 60,
}

KRAEUTERSUPPE = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Kräutersuppe",
    "gender": "f",
    "plural": "Kräutersuppen",
    "desc": "Eine Suppe aus Gemüse und Kräutern. Stillt Hunger und lässt ihn eine Weile"
    " langsamer wachsen.",
    "nutrition": 40,
    "effect": {"name": "gesättigt", "duration": 3600, "needs": {"food": 0.5}},
}

# Brot: die Grundversorgung, die es beim Wirt immer gibt.
BROT = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Brot",
    "gender": "n",
    "plural": "Brote",
    "desc": "Ein Laib Brot. Stillt Hunger.",
    "nutrition": 40,
}

GETRAENK = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Getränk",
    "gender": "n",
    "plural": "Getränke",
    "desc": "Ein einfaches Getränk. Stillt Durst.",
    "hydration": 40,
}

HEILTRANK = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Heiltrank",
    "gender": "m",
    "plural": "Heiltränke",
    "desc": "Ein Heiltrank. Gibt sofort 3 Trefferpunkte und eine Minute lang alle 10 Sekunden"
    " einen weiteren. Stillt keinen Durst.",
    "hydration": 0,
    "restores": {"hp": 3},
    "effect": {"name": "Heilung", "duration": 60, "regen": {"hp": 1}},
}

# ----------------------------------------------------------------------
# Schlüssel. Ein Schlüssel öffnet jede Tür, die im Karteneditor seine
# Kennung als „Schlüssel“ trägt (`fits`); im Spiel steht die Kennung als
# Marke in der Gruppe `schluessel` an ihm. Name und Beschreibung sind
# einfache, sachliche Texte; der Besitzer überschreibt sie.
# ----------------------------------------------------------------------


def _schluessel(
    fits,
    key="Schlüssel",
    gender="m",
    plural="Schlüssel",
    desc="Ein Schlüssel. Er passt zu einer bestimmten Tür.",
    single_use=True,
):
    """
    Ein Schlüssel, der zu den Türen mit der Kennung `fits` passt.

    Args:
        fits (str): Die Kennung, wie sie im Karteneditor an der Tür steht.
        key, gender, plural (str): Name und Grammatik des Schlüssels.
        desc (str): Seine Beschreibung.
        single_use (bool): Der Schlüssel ist nach einmal Ab- oder
            Aufschließen verbraucht (Entscheidung des Besitzers,
            10.12.2026). Mit `False` hält er ewig.

    Returns:
        dict: Der Prototyp.

    """
    return {
        "typeclass": "typeclasses.objects.Object",
        "key": key,
        "gender": gender,
        "plural": plural,
        "desc": desc,
        "single_use": single_use,
        "tags": [(fits, "schluessel")],
    }


# Der Schlüssel zur Tür zwischen Baumbar und Keller, wenn sie im Editor die
# Kennung „kellertuer“ bekommt.
KELLERSCHLUESSEL = _schluessel("kellertuer")

# ----------------------------------------------------------------------
# NPCs. Was sie sagen und tun, steht in ihren Klassen unter
# `world/nereid/npcs/` (Auslöser und Abläufe, siehe `world/npcs.py`).
# ----------------------------------------------------------------------

# Der Wirt heißt Naldor; "Wirt" findet ihn auch.
WIRT = {"typeclass": "world.nereid.npcs.baumbar.Wirt", "key": "Naldor", "aliases": ["Wirt"]}
HAENDLER = {"typeclass": "world.nereid.npcs.baumbar.Haendler", "key": "Händler"}


# Die Gildenmeister (`world/nereid/npcs/gilden.py`); alle heißen
# "Gildenmeister", welche Gilde es ist, sagen sie selbst.
def _gildenmeister(cls):
    """Baut den Prototyp eines Gildenmeisters."""
    return {
        "typeclass": f"world.nereid.npcs.gilden.{cls}",
        "key": "Gildenmeister",
        "aliases": ["Meister"],
    }


GILDENMEISTER_JAEGER = _gildenmeister("JaegerMeister")
GILDENMEISTER_SCHNEIDER = _gildenmeister("SchneiderMeister")
GILDENMEISTER_SCHMIEDE = _gildenmeister("SchmiedeMeister")
GILDENMEISTER_KOECHE = _gildenmeister("KoecheMeister")
GILDENMEISTER_ALCHEMISTEN = _gildenmeister("AlchemistenMeister")

# ----------------------------------------------------------------------
# Gegner. Ihre Werte stehen in den Klassen in `typeclasses/mobs.py`.
# ----------------------------------------------------------------------

RATTE = {"typeclass": "typeclasses.mobs.Ratte", "key": "Ratte"}
RIESENRATTE = {"typeclass": "typeclasses.mobs.Riesenratte", "key": "Riesenratte"}
FLEDERMAUS = {"typeclass": "typeclasses.mobs.Fledermaus", "key": "Fledermaus"}
RIESENASSEL = {"typeclass": "typeclasses.mobs.Riesenassel", "key": "Riesenassel"}
RIESENTAUSENDFUESSLER = {
    "typeclass": "typeclasses.mobs.Riesentausendfuessler",
    "key": "Riesentausendfüßler",
}
RATTENSOLDAT = {"typeclass": "typeclasses.mobs.Rattensoldat", "key": "Rattensoldat"}
RIESENSPINNE = {"typeclass": "typeclasses.mobs.Riesenspinne", "key": "Riesenspinne"}
ORK = {"typeclass": "typeclasses.mobs.Ork", "key": "Ork"}
KOBOLD = {"typeclass": "typeclasses.mobs.Kobold", "key": "Kobold"}
# Tiere der Wildnis; sie tragen kein Lapis (`world/nereid/bestaende.py`)
HASE = {"typeclass": "typeclasses.mobs.Hase", "key": "Hase"}
WILDSCHWEIN = {"typeclass": "typeclasses.mobs.Wildschwein", "key": "Wildschwein"}
