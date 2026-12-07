from textwrap import dedent

def menunode_welcome(caller):
    """Starting page."""
    text = dedent(
        """\
        |wWilkommen zur Charaktererstellung!|n
        """
    )
    char = caller.new_char
    char.db.characteristic_points = 40
    char.db.resistance_skill_points = 50
    char.db.combat_skill_points = 50

    help = "You can explain the commands for exiting and resuming more specifically here."
    options = {"desc": "Weiter", "goto": "menunode_race_base"}
    return (text, help), options
