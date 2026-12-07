"""
Kleiner Telnet-Client zum Testen: schickt Befehle an einen laufenden Server
und gibt den Mitschnitt aus.

    python tools/play.py <konto> "befehl 1" "befehl 2" ...

Das Passwort steht nicht auf der Befehlszeile, wo es in der
Befehlsgeschichte und in der Prozessliste zu sehen wäre. Es kommt aus der
Umgebungsvariablen `MURIAS_PASSWORT`; ist sie nicht gesetzt, wird danach
gefragt.

Schalter:
    --host <name>   Rechner des Servers (Standard: localhost)
    --port <nummer> Telnet-Port (Standard: 4000)
    --ansi          Farbcodes in der Ausgabe behalten

"""

import argparse
import getpass
import os
import re
import socket
import time

IAC = 255
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
def strip_telnet(data):
    """Telnet-Verhandlungen (IAC ...) aus den Rohdaten entfernen."""
    out = bytearray()
    i = 0
    while i < len(data):
        byte = data[i]
        if byte == IAC and i + 1 < len(data):
            command = data[i + 1]
            if command == 250:  # Subnegotiation bis IAC SE
                end = data.find(bytes([IAC, 240]), i)
                i = len(data) if end < 0 else end + 2
            elif command in (251, 252, 253, 254):
                i += 3
            else:
                i += 2
        else:
            out.append(byte)
            i += 1
    return out.decode("utf-8", errors="replace")


def read(sock, wait=0.6):
    time.sleep(wait)
    chunks = b""
    sock.settimeout(0.3)
    try:
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                break
            chunks += chunk
    except socket.timeout:
        pass
    return strip_telnet(chunks).replace("\r", "")


def play(account, password, commands, keep_ansi=False, host="localhost", port=4000):
    """
    Meldet sich an, schickt die Befehle nacheinander und sammelt die Antworten.

    Returns:
        str: Der Mitschnitt. Das Passwort steht nicht darin.

    """
    transcript = []
    with socket.create_connection((host, port)) as sock:
        read(sock, 1.0)
        for command in [f"connect {account} {password}", *commands]:
            sock.sendall(command.encode("utf-8") + b"\n")
            output = read(sock)
            if not keep_ansi:
                output = ANSI.sub("", output)
            shown = "connect ..." if command.startswith("connect ") else command
            transcript.append(f"> {shown}\n{output.strip()}\n")
    return "\n".join(transcript)


def main():
    parser = argparse.ArgumentParser(
        description="Schickt Befehle an einen laufenden Server und gibt den Mitschnitt aus.",
        epilog="Das Passwort kommt aus MURIAS_PASSWORT oder wird abgefragt.",
    )
    parser.add_argument("konto")
    parser.add_argument("befehle", nargs="*")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=4000)
    parser.add_argument("--ansi", action="store_true", help="Farbcodes behalten")
    args = parser.parse_args()
    password = os.environ.get("MURIAS_PASSWORT") or getpass.getpass(f"Passwort für {args.konto}: ")
    print(play(args.konto, password, args.befehle, args.ansi, args.host, args.port))


if __name__ == "__main__":
    main()
