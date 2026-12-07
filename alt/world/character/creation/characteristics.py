from .race import _RACE_INFO


def menunode_characteristic_choose(caller, raw_string, **kwargs):
    char = caller.new_char
    points = char.db.characteristic_points
    characteristics = [
        trait_key
        for trait_key in char.traits.all()
        if trait_key.startswith("characteristic_")
    ]
    text = "Wähle eine Charakteristik die du erhöhen oder senken willst:\n"
    if points > 0:
        text += f"Du hast noch {points} Punkte verfügbar.\n"
    else:
        text += "Du hast keine Punkte mehr verfügbar."
    options = [
        {
            "desc": f"{char.traits[trait_key].name} ({char.traits[trait_key].base})",
            "goto": ("menunode_characteristic_action", {"trait_key": trait_key}),
        }
        for trait_key in characteristics
    ]
    options.append(
        {
            "key": ("w", "weiter", "n", "next"),
            "desc": "Fertig / Weiter",
            "goto": "menunode_resistance_skill_choose",
        }
    )
    return text, options


def menunode_characteristic_action(caller, raw_string, **kwargs):
    char = caller.new_char
    trait_key = kwargs.get("trait_key")
    if not trait_key:
        return "Kein Trait übergeben. Wähle erneut.", (
            {"desc": "Zurück", "goto": "menunode_characteristic_choose"},
        )
    trait = char.traits[trait_key]
    minimum = _RACE_INFO[char.db.race]["minmax"][trait_key]["min"]
    maximum = _RACE_INFO[char.db.race]["minmax"][trait_key]["max"]

    points = char.db.characteristic_points

    text = f"{trait.name} ist aktuell {trait.base}.\n"
    text += f"Du kannst diese Charakteristik bis zu einem Wert von {minimum} senken\n"
    text += f"oder bis zu einem Wert von {maximum} erhöhen.\n"
    text += f"Du hast noch {points} verfügbar.\n"

    options = (
        {
            "key": ("+", "erhöhen", "e", "inc", "i"),
            "desc": "Erhöhen",
            "goto": (
                "menunode_characteristic_enter_amount",
                {"trait_key": trait_key, "sign": +1},
            ),
        },
        {
            "key": ("-", "senken", "s", "dec", "d"),
            "desc": "Senken",
            "goto": (
                "menunode_characteristic_enter_amount",
                {"trait_key": trait_key, "sign": -1},
            ),
        },
        {
            "key": ("z", "zurück", "back", "b"),
            "desc": "Zurück",
            "goto": "menunode_characteristic_choose",
        },
    )
    return text, options


def menunode_characteristic_enter_amount(caller, raw_string, **kwargs):
    """
    Fragt den Änderungsbetrag ab. Leere Eingabe:
    - mit prev_entry: akzeptieren und anwenden
    - ohne prev_entry: abbrechen/zurück
    """
    char = caller.new_char
    trait_key = kwargs["trait_key"]
    sign = int(kwargs.get("sign", 1))
    prev_entry = kwargs.get("prev_entry")

    # Aktuellen Wert nur zur Info anzeigen
    trait = char.traits[trait_key]

    if prev_entry:
        text = (
            f"{trait.name} ist aktuell {trait.base}.\n"
            f"Eingegebener Betrag: {prev_entry}.\n"
            "Drücke <Return> zum Bestätigen oder gib eine andere Zahl ein."
        )
    else:
        text = (
            f"{trait.name} ist aktuell {trait.base}.\n"
            f"Gib die Menge an, um die {trait.name} "
            f"{'erhöht' if sign > 0 else 'gesenkt'} werden soll "
            "(ganze Zahl > 0) oder <Return> zum Abbrechen."
        )

    options = {
        "key": "_default",
        "goto": (
            menunode_characteristic_set_amount,
            {"trait_key": trait_key, "sign": sign, "prev_entry": prev_entry},
        ),
    }
    return text, options


def menunode_characteristic_set_amount(caller, raw_string, **kwargs):
    """
    Validiert die Eingabe. Bei leerer Eingabe:
      - Wenn prev_entry vorhanden: anwenden
      - Sonst abbrechen/zurück ins Auswahlmenü
    Bei gültiger Zahl: zum Eingabenode zurück, mit prev_entry gesetzt.
    """
    char = caller.new_char
    trait_key = kwargs["trait_key"]
    sign = int(kwargs.get("sign", 1))
    prev_entry = kwargs.get("prev_entry")

    trait = char.traits[trait_key]
    minimum = _RACE_INFO[char.db.race]["minmax"][trait_key]["min"]
    maximum = _RACE_INFO[char.db.race]["minmax"][trait_key]["max"]

    inp = raw_string.strip()

    # Leere Eingabe = OK/Abort
    if not inp:
        if prev_entry:
            # Anwenden
            try:
                amount = int(prev_entry)
            except ValueError:
                caller.msg("Interner Fehler: ungültige gemerkte Zahl.")
                return "menunode_characteristic_enter_amount"

            new_val = trait.base + sign * amount

            if sign == 1:
                caller.msg(f"Du hast {amount} Punkte auf {trait.name} verteilt.")
                char.db.characteristic_points -= amount
            if sign == -1:
                caller.msg(f"Du hast {amount} Punkte von {trait.name} genommen.")
                char.db.characteristic_points += amount

            # setze den neuen wert
            if hasattr(trait, "base"):
                trait.base = new_val
            else:
                caller.msg("Konnte den Wert nicht setzen.")
                return "menunode_characteristic_choose"

            caller.msg(f"{trait.name} ist jetzt {trait.base}.")
            return "menunode_characteristic_choose"
        else:
            caller.msg("Abgebrochen.")
            return "menunode_characteristic_choose"

    # Es wurde etwas eingegeben: validieren
    try:
        amount = int(inp)
    except ValueError:
        caller.msg("Bitte gib eine ganze Zahl ein.")
        # alten Node erneut anzeigen, ohne prev_entry zu setzen
        return None, {"trait_key": trait_key, "sign": sign}

    if amount <= 0:
        caller.msg("Die Zahl muss größer als 0 sein.")
        return None, {"trait_key": trait_key, "sign": sign}

    if sign == 1 and char.db.characteristic_points - amount < 0:
        caller.msg("Dafür hast du nicht mehr genug Punkte.")
        return None, {"trait_key": trait_key, "sign": sign}

    if sign == 1 and trait.base + amount > maximum:
        caller.msg(f"Du kannst {trait.name} nicht über {maximum} erhöhen.")
        return None, {"trait_key": trait_key, "sign": sign}

    if sign == -1 and trait.base - amount < minimum:
        caller.msg(f"Du kannst {trait.name} nicht unter {minimum} senken.")
        return None, {"trait_key": trait_key, "sign": sign}

    # Zahl ist gültig -> zum Eingabenode zurück und Vorschau/Bestätigen erlauben
    return None, {"trait_key": trait_key, "sign": sign, "prev_entry": str(amount)}
