"""

Lockfuncs

Lock functions are functions available when defining lock strings,
which in turn limits access to various game systems.

All functions defined globally in this module are assumed to be
available for use in lockstrings to determine access. See the
Evennia documentation for more info on locks.

A lock function is always called with two arguments, accessing_obj and
accessed_obj, followed by any number of arguments. All possible
arguments should be handled with *args, **kwargs. The lock function
should handle all eventual tracebacks by logging the error and
returning False.

Lock functions in this module extend (and will overload same-named)
lock functions from evennia.locks.lockfuncs.

"""

# def myfalse(accessing_obj, accessed_obj, *args, **kwargs):
#    """
#    called in lockstring with myfalse().
#    A simple logger that always returns false. Prints to stdout
#    for simplicity, should use utils.logger for real operation.
#    """
#    print "%s tried to access %s. Access denied." % (accessing_obj, accessed_obj)
#    return False


def guild_member(accessing_obj, accessed_obj, *args, **kwargs):
    """
    Wahr, wenn `accessing_obj` in einer der Gilden ist, die `accessed_obj`
    in seinem Attribut `guilds` nennt, oder wenn dort keine Gilde steht. So sehen und finden nur Kenner ein
    Vorkommen (`typeclasses/deposits.py`). Die Mitgliedschaft ist eine
    Marke in der Gruppe `gilde`.

    Usage:
        guild_member()

    Args:
        accessing_obj (Object): Wer zugreift; bei einem Befehl dessen Rufer.
        accessed_obj (Object): Das Ding mit dem Attribut `guilds`.
        *args: Nicht benutzt.
        **kwargs: Nicht benutzt.

    Returns:
        bool: Ob eine der Gilden passt.

    """
    if hasattr(accessing_obj, "obj"):
        accessing_obj = accessing_obj.obj
    guilds = accessed_obj.attributes.get("guilds") or []
    if not guilds:
        # ein Vorkommen ohne Gilde ist frei: Jeder sieht und sammelt es
        return True
    from world.regeln import GUILD_CATEGORY

    return any(accessing_obj.tags.has(guild, category=GUILD_CATEGORY) for guild in guilds)
