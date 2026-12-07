from textwrap import dedent

#########################################################
#                  Starting Objects
#########################################################

# for a real game, you would most likely want to build this list from
# your existing game prototypes module(s), but for a demo this'll do!
_EXAMPLE_PROTOTYPES = [
    # starter sword prototype
    {
        "key": "Schwert",
        "desc": "This sword will do fine for stabbing things.",
        "tags": [("sword", "weapon")],
    },
    # starter staff prototype
    {
        "key": "Stab",
        "desc": "You could hit things with it, or maybe use it as a spell focus.",
        "tags": [("staff", "weapon"), ("staff", "focus")],
    },
]

def menunode_choose_objects(caller, raw_string, **kwargs):
    """Selecting objects to start with"""
    char = caller.new_char

    # another decision, so save the resume point
    char.db.chargen_step = "menunode_choose_objects"

    text = dedent(
        """\
        |wStarting Objects|n

        Whether it's a cosmetic outfit, a starting weapon, or a professional
        tool kit, you probably want to let your players have a choice in
        what objects they start out with.
        """
    )

    help = (
        "An overview of what the choice affects - whether it's purely aesthetic or mechanical, and"
        " whether you can change it later - are good here."
    )

    options = []

    for proto in _EXAMPLE_PROTOTYPES:
        # use the key as the option description, but pass the whole prototype
        options.append(
            {
                "desc": f"Choose {proto['key']}",
                "goto": (_set_object_choice, {"proto": proto}),
            }
        )

    options.append(
        {
            "key": ("(Back)", "back", "b"),
            "desc": "Go back to the previous step",
            "goto": "menunode_spend_points",
        }
    )

    return (text, help), options


def _set_object_choice(caller, raw_string, proto, **kwargs):
    """Save the selected starting object(s)"""

    # we DON'T want to actually create the object, yet! that way players can still go back and
    # change their mind instead, we save what object was chosen - in this case, by saving the
    # prototype dict to the character
    caller.new_char.db.starter_weapon = proto

    # continue to the next step
    return "menunode_choose_name"
