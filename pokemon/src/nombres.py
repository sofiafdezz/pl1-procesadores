"""
Nombres reservados de Pokémon TCG Live (Apartado 2).

La gramática reconoce los nombres por su patrón, sin lista cerrada. Aquí se
comprueban los de cartas y ataques contra un índice construido en tiempo de
ejecución a partir de los logs del corpus (logs/) y de pokemon/diccionario/extra.txt.
Los Pokémon cuentan como cartas; los nombres de jugador no se indexan.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from pokemon.src.PokemonParser import PokemonParser
from pokemon.src.PokemonVisitor import PokemonVisitor

CARTA = "CARTA"
ATAQUE = "ATAQUE"


def normalizar(nombre: str) -> str:
    """Unifica apóstrofo curvo y recto y colapsa espacios."""
    return re.sub(r"\s+", " ", nombre.replace("’", "'").strip())


def texto(ctx) -> str:
    """Texto de un nodo tal como aparece en el log.

    ctx.getText() pega los tokens sin los espacios descartados por el lexer
    ("MegaLucarioex"); esto recupera el fragmento original ("Mega Lucario ex").
    """
    ini, fin = ctx.start, ctx.stop
    if fin is None or fin.stop < ini.start:
        return normalizar(ini.text)
    return normalizar(ini.getInputStream().getText(ini.start, fin.stop))


class NameIndex:
    """Índice de nombres reservados. Fichero: "CATEGORIA<TAB>Nombre" por línea; '#' comenta."""

    def __init__(self):
        self.nombres: dict[str, set[str]] = {}

    def anadir(self, categoria: str, nombre: str):
        self.nombres.setdefault(categoria, set()).add(normalizar(nombre))

    def contiene(self, categoria: str, nombre: str) -> bool:
        return normalizar(nombre) in self.nombres.get(categoria, ())

    def total(self) -> int:
        return sum(len(s) for s in self.nombres.values())

    def cargar(self, fichero: Path):
        for linea in fichero.read_text(encoding="utf-8-sig").splitlines():
            linea = linea.strip()
            if not linea or linea.startswith("#"):
                continue
            partes = linea.split("\t", 1)
            if len(partes) == 2:
                self.anadir(partes[0].strip(), partes[1])

    def guardar(self, fichero: Path):
        lineas = ["# Generado por comprobar_logs.py a partir de logs/ y extra.txt. No editar a mano."]
        for cat in sorted(self.nombres):
            lineas += [f"{cat}\t{n}" for n in sorted(self.nombres[cat])]
        fichero.parent.mkdir(parents=True, exist_ok=True)
        fichero.write_text("\n".join(lineas) + "\n", encoding="utf-8")


@dataclass
class Aparicion:
    categoria: str
    nombre: str
    linea: int
    columna: int      # empieza en 1, como en error.py


class NameCollector(PokemonVisitor):
    """Recorre el árbol y anota cada nombre de carta, Pokémon o ataque con su posición."""

    def __init__(self):
        self.apariciones: list[Aparicion] = []

    def visitCard(self, ctx: PokemonParser.CardContext):
        self._anotar(CARTA, ctx)

    def visitPokemon(self, ctx: PokemonParser.PokemonContext):
        self._anotar(CARTA, ctx)

    def visitMove(self, ctx: PokemonParser.MoveContext):
        self._anotar(ATAQUE, ctx)

    def _anotar(self, categoria, ctx):
        self.apariciones.append(Aparicion(categoria, texto(ctx), ctx.start.line, ctx.start.column + 1))
