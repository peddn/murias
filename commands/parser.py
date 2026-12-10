"""
Eingaben einem Befehl zuordnen, mit den Durchgängen der Karten.

Die Eingaben eines Durchgangs (etwa „zwänge durch spalt“) sind keine
festen Befehle. Evennia ordnet eine Eingabe über eine Funktion einem
Befehl zu, die sich in den Einstellungen tauschen lässt
(`COMMAND_PARSER`). `cmdparser` hier sieht zuerst nach, ob die Eingabe zu
einem Durchgang im Raum gehört, und gibt sonst an Evennias eigene weiter.
So kann ein Durchgang jedes Verb haben, auch eines, das schon ein Befehl
ist (`klettere`).

Evennia lädt dieses Modul beim Start seiner Befehlsverarbeitung; was es
sonst braucht, lädt es deshalb erst beim Aufruf, sonst entstünde ein Kreis.
"""


def find_passage(caller, raw_string, session=None):
    """
    Sucht den Durchgang im Raum, zu dem eine Eingabe gehört.

    Args:
        caller (Session, Account or Object): Wer die Eingabe gemacht hat.
        raw_string (str): Die Eingabe.
        session (Session, optional): Seine Sitzung.

    Returns:
        PassageExit or None: Der Durchgang.

    """
    from typeclasses.exits import PassageExit

    obj = caller if hasattr(caller, "location") else getattr(session or caller, "puppet", None)
    location = getattr(obj, "location", None)
    if not location:
        return None
    for exit_obj in location.exits:
        if isinstance(exit_obj, PassageExit) and exit_obj.matches(raw_string):
            return exit_obj
    return None


def cmdparser(raw_string, cmdset, caller, match_index=None, session=None, **kwargs):
    """
    Ordnet eine Eingabe einem Befehl zu (`COMMAND_PARSER` in den
    Einstellungen). Gehört sie zu einem Durchgang im Raum, ist das ein
    `CmdPassage`; sonst entscheidet Evennias eigene Zuordnung.

    Args:
        raw_string (str): Die Eingabe.
        cmdset (CmdSet): Die Befehle, die gerade gelten.
        caller (Session, Account or Object): Wer die Eingabe gemacht hat.
        match_index (int, optional): Wie bei Evennia.
        session (Session, optional): Seine Sitzung.
        **kwargs: Wie bei Evennia.

    Returns:
        list: Die Treffer, wie Evennias `cmdparser` sie liefert.

    """
    from evennia.commands.cmdparser import cmdparser as evennia_cmdparser
    from evennia.commands.cmdparser import create_match

    passage = find_passage(caller, raw_string, session)
    if passage:
        from commands.durchgaenge import CmdPassage
        from world.karten import normalize_command

        cmd = CmdPassage()
        cmd.passage = passage
        text = normalize_command(raw_string)
        return [create_match(text, text, cmd, None)]
    return evennia_cmdparser(
        raw_string, cmdset, caller, match_index=match_index, session=session, **kwargs
    )
