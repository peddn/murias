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
STREITAXT = _weapon("Streitaxt", "f", "Streitäxte", "1W8", enc=2)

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
# Rüstungsteile: je Stufe (`regeln.ARMOUR_GRADES`) eines für jede Zone
# (`regeln.ZONES`). Der Prototyp heißt <STUFE>_<ZONE>, etwa LEDER_BEINE;
# ein Builder erzeugt ihn mit `spawn LEDER_BEINE`.
#
# Die Namen schreibt der Besitzer. Was hier steht, sind Platzhalter nach
# einem Schema ("Lederbeinschutz"); je Teil Name, Geschlecht (m, f, n) und
# Mehrzahl. Ein Teil, das es nicht geben soll, einfach streichen.
# ----------------------------------------------------------------------

_ARMOUR_NAMES = {
    ("STOFF", "kopf"): ("Stoffkopfschutz", "m", "Stoffkopfschutze"),
    ("STOFF", "torso"): ("Stofftorsoschutz", "m", "Stofftorsoschutze"),
    ("STOFF", "arme"): ("Stoffarmschutz", "m", "Stoffarmschutze"),
    ("STOFF", "beine"): ("Stoffbeinschutz", "m", "Stoffbeinschutze"),
    ("LEDER", "kopf"): ("Lederkopfschutz", "m", "Lederkopfschutze"),
    ("LEDER", "torso"): ("Ledertorsoschutz", "m", "Ledertorsoschutze"),
    ("LEDER", "arme"): ("Lederarmschutz", "m", "Lederarmschutze"),
    ("LEDER", "beine"): ("Lederbeinschutz", "m", "Lederbeinschutze"),
    ("RING", "kopf"): ("Ringkopfschutz", "m", "Ringkopfschutze"),
    ("RING", "torso"): ("Ringtorsoschutz", "m", "Ringtorsoschutze"),
    ("RING", "arme"): ("Ringarmschutz", "m", "Ringarmschutze"),
    ("RING", "beine"): ("Ringbeinschutz", "m", "Ringbeinschutze"),
    ("SCHUPPEN", "kopf"): ("Schuppenkopfschutz", "m", "Schuppenkopfschutze"),
    ("SCHUPPEN", "torso"): ("Schuppentorsoschutz", "m", "Schuppentorsoschutze"),
    ("SCHUPPEN", "arme"): ("Schuppenarmschutz", "m", "Schuppenarmschutze"),
    ("SCHUPPEN", "beine"): ("Schuppenbeinschutz", "m", "Schuppenbeinschutze"),
    ("KETTEN", "kopf"): ("Kettenkopfschutz", "m", "Kettenkopfschutze"),
    ("KETTEN", "torso"): ("Kettentorsoschutz", "m", "Kettentorsoschutze"),
    ("KETTEN", "arme"): ("Kettenarmschutz", "m", "Kettenarmschutze"),
    ("KETTEN", "beine"): ("Kettenbeinschutz", "m", "Kettenbeinschutze"),
    ("PLATTEN", "kopf"): ("Plattenkopfschutz", "m", "Plattenkopfschutze"),
    ("PLATTEN", "torso"): ("Plattentorsoschutz", "m", "Plattentorsoschutze"),
    ("PLATTEN", "arme"): ("Plattenarmschutz", "m", "Plattenarmschutze"),
    ("PLATTEN", "beine"): ("Plattenbeinschutz", "m", "Plattenbeinschutze"),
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

for (_grade, _zone), (_key, _gender, _plural) in _ARMOUR_NAMES.items():
    _material, _ruined, _enc = _ARMOUR_GRADES[_grade]
    globals()[f"{_grade}_{_zone.upper()}"] = _armour(
        _key,
        _gender,
        _plural,
        _zone,
        regeln.ARMOUR_GRADES[_grade],
        round(_enc * dict(regeln.ZONE_CHANCES)[_zone] / 100),
        _material,
        _ruined,
    )

# ----------------------------------------------------------------------
# Beute, die Gegner zusätzlich zu ihrer Ausrüstung hinterlassen. Die
# Beschreibungen (`desc`) hier und im nächsten Abschnitt schreibt der
# Besitzer; "(Beschreibung fehlt.)" ist ein Platzhalter. Der Zusatz
# "Rohstoff: …" sollte stehen bleiben, er sagt dem Spieler, wozu das Ding
# taugt.
# ----------------------------------------------------------------------

EDELSTEIN = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Edelstein",
    "gender": "m",
    "plural": "Edelsteine",
    "desc": "(Beschreibung fehlt.)",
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
    "desc": "(Beschreibung fehlt.) Rohstoff: Fell.",
    "tags": [("fell", "crafting_material")],
}

FLEDERMAUSFLUEGEL = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Fledermausflügel",
    "gender": "m",
    "plural": "Fledermausflügel",
    "desc": "(Beschreibung fehlt.) Rohstoff: Leder.",
    "tags": [("leder", "crafting_material")],
}

CHITINPLATTE = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Chitinplatte",
    "gender": "f",
    "plural": "Chitinplatten",
    "desc": "(Beschreibung fehlt.) Rohstoff: Chitin.",
    "tags": [("chitin", "crafting_material")],
}

SPINNENSEIDE = {
    "typeclass": "typeclasses.objects.Object",
    "key": "Spinnenseide",
    "gender": "f",
    "plural": "Spinnenseiden",
    "desc": "(Beschreibung fehlt.) Rohstoff: Seide.",
    "tags": [("seide", "crafting_material")],
}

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
