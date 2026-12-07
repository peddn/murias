"""
Server startstop hooks

This module contains functions called by Evennia at various
points during its startup, reload and shutdown sequence. It
allows for customizing the server operation as desired.

This module must contain at least these global functions:

at_server_init()
at_server_start()
at_server_stop()
at_server_reload_start()
at_server_reload_stop()
at_server_cold_start()
at_server_cold_stop()

"""


def at_server_init():
    """
    This is called first as the server is starting up, regardless of how.
    """
    pass


def at_server_start():
    """
    This is called every time the server starts up, regardless of
    how it was shut down.
    """
    from django.conf import settings
    from evennia.contrib.grid import wilderness

    from world.wildlands.places import check_areas, sync_portals
    from world.wildlands.rooms import WildlandsMapProvider

    # Wildnis jeder Welt anlegen (geschieht nur beim ersten Mal) und die
    # Ausgänge der Orte zurück in die Wildnis abgleichen.
    for name, world_path in getattr(settings, "WILDLANDS_WORLDS", {}).items():
        wilderness.create_wilderness(name=name, mapprovider=WildlandsMapProvider(world_path))
        sync_portals(world_path, name)
    # Tippfehler in den Einstellungen der Orte ins Protokoll schreiben
    check_areas()


def at_server_stop():
    """
    This is called just before the server is shut down, regardless
    of it is for a reload, reset or shutdown.
    """
    pass


def at_server_reload_start():
    """
    This is called only when server starts back up after a reload.
    """
    pass


def at_server_reload_stop():
    """
    This is called only time the server stops before a reload.
    """
    pass


def at_server_cold_start():
    """
    This is called only when the server starts "cold", i.e. after a
    shutdown or a reset.
    """
    pass


def at_server_cold_stop():
    """
    This is called only when the server goes down due to a shutdown or
    reset.
    """
    pass
