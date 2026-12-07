from textwrap import dedent

from evennia.prototypes.spawner import spawn

#########################################################
#                     The End
#########################################################

# this method will be run to create the starting objects
def create_objects(character):
    """do the actual object spawning"""
    # since our example chargen saves the starting prototype to an attribute, we retrieve that here
    proto = dict(character.db.starter_weapon)
    # set the location to our character, so they actually have it
    proto["location"] = character
    # create the object
    spawn(proto)

def menunode_end(caller, raw_string):
    """End-of-chargen cleanup."""
    char = caller.new_char
    # since everything is finished and confirmed, we actually create the starting objects now
    create_objects(char)

    # clear in-progress status
    caller.new_char.attributes.remove("chargen_step")
    text = dedent(
        """
        Congratulations!

        You have completed character creation. Enjoy the game!
    """
    )
    return text, None
