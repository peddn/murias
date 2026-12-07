from textwrap import dedent

#########################################################
#                 Informational Pages
#########################################################

# Storing your information in a dictionary like this makes the menu nodes much cleaner,
# as well as making info easier to update. You can even import it from a different module,
# e.g. wherever you have the classes actually defined, so later updates only happen in one place.
_RACE_INFO = {
    # The keys here are the different options you can choose, and the values are the info pages
    "mensch": {
        "plural": "Menschen",
        "description": dedent(
            """\
            Die meisten Zwerge sind klein.
            """
        ),
        "minmax": {
            "characteristic_str": {
                "min": 3,
                "max": 18
            },
            "characteristic_dex": {
                "min": 3,
                "max": 18
            },
            "characteristic_con": {
                "min": 3,
                "max": 18
            },
            "characteristic_siz": {
                "min": 8,
                "max": 18
            },
            "characteristic_int": {
                "min": 8,
                "max": 18
            },
            "characteristic_pow": {
                "min": 3,
                "max": 18
            },
            "characteristic_cha": {
                "min": 3,
                "max": 18
            }
        }
    },
    "elf": {
        "plural": "Elfen",
        "description": dedent(
            """\
            Die meisten Elfen sind groß.
            """
        ),
        "minmax": {
            "str": {
                "min": 3,
                "max": 18
            },
            "dex": {
                "min": 3,
                "max": 18
            },
            "con": {
                "min": 3,
                "max": 18
            },
            "siz": {
                "min": 8,
                "max": 18
            },
            "int": {
                "min": 8,
                "max": 18
            },
            "pow": {
                "min": 3,
                "max": 18
            },
            "cha": {
                "min": 3,
                "max": 18
            }
        }
    }
}


def menunode_race_base(caller):
    """Base node for the informational choices."""
    # this is a base node for a decision, so we want to save the character's progress here
    caller.new_char.db.chargen_step = "menunode_race_base"

    text = dedent(
        """\
        |wRasseninfos|n

        Erfahre und wähle deine Rasse:
        """
    )
    help = "A link to your wiki for more information on classes could be useful here."
    options = []
    # Build your options from your info dict so you don't need to update this to add new options
    for race in _RACE_INFO.keys():
        options.append(
            {
                "desc": f"Erfahre mehr über das Volk der |c{_RACE_INFO[race]["plural"]}|n",
                "goto": ("menunode_race_info", {"selected_race": race}),
            }
        )
    return (text, help), options


# putting your kwarg in the menu declaration helps keep track of what variables the node needs
def menunode_race_info(caller, raw_string, selected_race=None, **kwargs):
    """Informational overview of a particular class"""

    # sometimes weird bugs happen - it's best to check for them rather than let the game break
    if not selected_race:
        # reset back to the previous step
        caller.new_char.db.chargen_step = "menunode_welcome"
        # print error to player and quit the menu
        return "Hier ist etwas schief gelaufen. Versuche es nocheinmal."

    # Since you have all the info in a nice dict, you can just grab it to display here
    text = _RACE_INFO[selected_race]["description"]
    help = "If you want option-specific help, you can define it in your info dict and reference it."
    options = []

    # set an option for players to choose this class
    options.append(
        {
            "desc": f"Wähle das Volk der {_RACE_INFO[selected_race]["plural"]}",
            "goto": (_set_race, {"selected_race": selected_race}),
        }
    )

    # once again build your options from the same info dict
    for race in _RACE_INFO.keys():
        # make sure you don't print the currently displayed page as an option
        if race != selected_race:
            options.append(
                {
                    "desc": f"Erfahre mehr über die |c{_RACE_INFO[race]["plural"]}|n.",
                    "goto": ("menunode_race_info", {"selected_race": race}),
                }
            )
    return (text, help), options


def _set_race(caller, raw_string, selected_race=None, **kwargs):
    # a class should always be selected here
    if not selected_race:
        # go back to the base node for this decision
        return "menunode_race_base"

    char = caller.new_char
    # any special code for setting this option would go here!
    # but we'll just set an attribute
    char.db.race = selected_race
    # TODO Set traits for the races

    # move on to the next step!
    return "menunode_characteristic_choose"
