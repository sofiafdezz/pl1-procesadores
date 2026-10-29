# Nivel Avanzado: Estado de Partida y Visitor (Carlos — M4)

## 1. Responsabilidad y Requisitos

El enunciado exige implementar un **simulacro de tabla de símbolos** mediante el patrón **Visitor** de ANTLR4 que recorra el AST del log turno a turno y genere un **resumen de partida por pantalla** con:
- Ganador de la partida.
- Número total de turnos.
- Pokémon activo y banca final de cada jugador.
- Cartas de premio restantes (inician en 6).
- Cartas en mano (número y nombres desglosados).
- Daño total infligido acumulado.
- Pokémon rivales puestos K.O.
- Estadísticas adicionales (energías unidas y evoluciones).

---

## 2. Arquitectura de la Solución

El sistema se divide en tres componentes desacoplados:

1. **`pokemon/src/game_state.py`**: Modelo de datos orientado a objetos que mantiene el estado global y por jugador.
2. **`pokemon/src/visitor.py`**: Clase `PokemonGameStateVisitor` que hereda del `PokemonVisitor` generado por ANTLR y actualiza el estado ante cada evento del árbol sintáctico.
3. **`pokemon/src/analizar_log.py`**: Punto de entrada que ejecuta el análisis sintáctico con `GestorErrores`, pasa el AST al Visitor e imprime el resumen.

```text
Log (.txt) ──> Lexer + Parser ──> AST ──> PokemonGameStateVisitor ──> GameState ──> print_summary()
```

---

## 3. Código Fuente

### 3.1 Modelo de Estado (`pokemon/src/game_state.py`)

```python
from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class PlayerState:
    name: str
    active_pokemon: Optional[str] = None
    bench: List[str] = field(default_factory=list)
    hand: List[str] = field(default_factory=list)
    prizes_remaining: int = 6
    kos_scored: int = 0
    total_damage_dealt: int = 0
    attacks_used: List[str] = field(default_factory=list)
    energies_attached: int = 0
    evolutions_performed: int = 0

    def add_cards_to_hand(self, card_names: List[str]) -> None:
        self.hand.extend(card_names)

    def remove_card_from_hand(self, card_name: str) -> bool:
        if card_name in self.hand:
            self.hand.remove(card_name)
            return True
        return False

    def play_active(self, pokemon_name: str) -> None:
        self.remove_card_from_hand(pokemon_name)
        self.active_pokemon = pokemon_name

    def play_bench(self, pokemon_name: str) -> None:
        self.remove_card_from_hand(pokemon_name)
        self.bench.append(pokemon_name)

    def evolve_pokemon(self, base_name: str, evolved_name: str) -> None:
        self.remove_card_from_hand(evolved_name)
        self.evolutions_performed += 1
        if self.active_pokemon == base_name:
            self.active_pokemon = evolved_name
        elif base_name in self.bench:
            idx = self.bench.index(base_name)
            self.bench[idx] = evolved_name

    def switch_pokemon(self, bench_pokemon: str) -> None:
        if bench_pokemon in self.bench and self.active_pokemon:
            old_active = self.active_pokemon
            idx = self.bench.index(bench_pokemon)
            self.bench[idx] = old_active
            self.active_pokemon = bench_pokemon

    def register_attack(self, attack_name: str, damage: int) -> None:
        self.attacks_used.append(attack_name)
        self.total_damage_dealt += damage

    def register_ko_inflicted(self) -> None:
        self.kos_scored += 1

    def take_prizes(self, count: int = 1) -> None:
        self.prizes_remaining = max(0, self.prizes_remaining - count)

    def remove_knocked_out(self, pokemon_name: str) -> None:
        if self.active_pokemon == pokemon_name:
            self.active_pokemon = None
        elif pokemon_name in self.bench:
            self.bench.remove(pokemon_name)


@dataclass
class GameState:
    players: Dict[str, PlayerState] = field(default_factory=dict)
    current_turn_player: Optional[str] = None
    turn_count: int = 0
    winner: Optional[str] = None
    conceded: bool = False

    def get_or_create_player(self, name: str) -> PlayerState:
        clean_name = name.strip()
        if clean_name not in self.players:
            self.players[clean_name] = PlayerState(name=clean_name)
        return self.players[clean_name]

    def set_active_turn(self, player_name: str) -> None:
        self.current_turn_player = player_name.strip()
        self.turn_count += 1
        self.get_or_create_player(self.current_turn_player)

    def print_summary(self) -> None:
        print("\n" + "=" * 65)
        print("          RESUMEN DE LA PARTIDA — POKÉMON TCG LIVE")
        print("=" * 65)
        
        if self.winner:
            motivo = " (por concesión)" if self.conceded else " (todos los premios tomados)"
            print(f"  🏆 GANADOR:          {self.winner}{motivo}")
        else:
            print("  🏆 GANADOR:          Partida no concluida o empate")
            
        print(f"  ⏱️  TURNOS JUGADOS:   {self.turn_count}")
        print("-" * 65)

        for name, p in self.players.items():
            print(f"\n  👤 JUGADOR: {name.upper()}")
            print(f"     • Pokémon Activo:        {p.active_pokemon or 'Ninguno / K.O.'}")
            bench_str = ", ".join(p.bench) if p.bench else "Vacía"
            print(f"     • Banca ({len(p.bench)} Pokémon):       {bench_str}")
            print(f"     • Premios restantes:     {p.prizes_remaining} / 6")
            print(f"     • Pokémon rivales K.O.:  {p.kos_scored}")
            print(f"     • Daño total infligido:  {p.total_damage_dealt} HP")
            print(f"     • Energías unidas:       {p.energies_attached}")
            print(f"     • Evoluciones:           {p.evolutions_performed}")
            
            print(f"     • Cartas en mano ({len(p.hand)}):")
            if p.hand:
                conteo_cartas: Dict[str, int] = {}
                for c in p.hand:
                    conteo_cartas[c] = conteo_cartas.get(c, 0) + 1
                for c_name, count in sorted(conteo_cartas.items()):
                    cant = f" x{count}" if count > 1 else ""
                    print(f"         - {c_name}{cant}")
            else:
                print("         (Mano vacía o no revelada en el log)")

        print("\n" + "=" * 65 + "\n")
```

---

### 3.2 Visitor del AST (`pokemon/src/visitor.py`)

```python
import sys
import os
from antlr4.tree.Tree import ParseTreeVisitor

try:
    from pokemon.src.PokemonVisitor import PokemonVisitor
except (ImportError, ModuleNotFoundError):
    from PokemonVisitor import PokemonVisitor

from pokemon.src.game_state import GameState
from pokemon.src.nombres import texto


def obtener_texto(nodo) -> str:
    if nodo is None:
        return ""
    if isinstance(nodo, list):
        if not nodo:
            return ""
        nodo = nodo[0]
    return texto(nodo)


class PokemonGameStateVisitor(PokemonVisitor):
    def __init__(self):
        super().__init__()
        self.state = GameState()
        self.last_card_receiver = None

    def visitGame(self, ctx):
        self.visitChildren(ctx)
        return self.state

    def visitTurnBlock(self, ctx):
        if ctx.player():
            jugador = obtener_texto(ctx.player())
            self.state.set_active_turn(jugador)
            self.last_card_receiver = jugador
        return self.visitChildren(ctx)

    def visitSetupBlock(self, ctx):
        self.state.current_turn_player = None
        return self.visitChildren(ctx)

    def visitDrawAction(self, ctx):
        if ctx.player():
            jugador = obtener_texto(ctx.player())
            self.last_card_receiver = jugador
            p = self.state.get_or_create_player(jugador)
            if ctx.card():
                nombre_carta = obtener_texto(ctx.card())
                p.add_cards_to_hand([nombre_carta])
        return self.visitChildren(ctx)

    def visitCardListItem(self, ctx):
        destinatario = self.last_card_receiver or self.state.current_turn_player
        if destinatario and ctx.cardList():
            cartas = [obtener_texto(c) for c in ctx.cardList().card()]
            p = self.state.get_or_create_player(destinatario)
            p.add_cards_to_hand(cartas)
        return self.visitChildren(ctx)

    def visitHandAddAction(self, ctx):
        if ctx.player():
            jugador = obtener_texto(ctx.player())
            p = self.state.get_or_create_player(jugador)
            if ctx.card():
                p.add_cards_to_hand([obtener_texto(ctx.card())])
        return self.visitChildren(ctx)

    def visitPlayActiveAction(self, ctx):
        if ctx.player() and ctx.card():
            jugador = obtener_texto(ctx.player())
            pkmn = obtener_texto(ctx.card())
            p = self.state.get_or_create_player(jugador)
            p.play_active(pkmn)
        return self.visitChildren(ctx)

    def visitPlayBenchAction(self, ctx):
        if ctx.player() and ctx.card():
            jugador = obtener_texto(ctx.player())
            pkmn = obtener_texto(ctx.card())
            p = self.state.get_or_create_player(jugador)
            p.play_bench(pkmn)
        return self.visitChildren(ctx)

    def visitPlayTrainerAction(self, ctx):
        if ctx.player() and ctx.card():
            jugador = obtener_texto(ctx.player())
            carta = obtener_texto(ctx.card())
            p = self.state.get_or_create_player(jugador)
            p.remove_card_from_hand(carta)
        return self.visitChildren(ctx)

    def visitAttachEnergyAction(self, ctx):
        if ctx.player():
            jugador = obtener_texto(ctx.player())
            p = self.state.get_or_create_player(jugador)
            p.energies_attached += 1
            if ctx.energy:
                p.remove_card_from_hand(obtener_texto(ctx.energy))
        return self.visitChildren(ctx)

    def visitEvolveAction(self, ctx):
        if ctx.player() and ctx.base and ctx.evolved:
            jugador = obtener_texto(ctx.player())
            base_pkmn = obtener_texto(ctx.base)
            evolved_pkmn = obtener_texto(ctx.evolved)
            p = self.state.get_or_create_player(jugador)
            p.evolve_pokemon(base_pkmn, evolved_pkmn)
        return self.visitChildren(ctx)

    def visitSwitchAction(self, ctx):
        if ctx.newActive:
            jugador = obtener_texto(ctx.newActive.player())
            nuevo_activo = obtener_texto(ctx.newActive.pokemon())
            p = self.state.get_or_create_player(jugador)
            p.switch_pokemon(nuevo_activo)
        return self.visitChildren(ctx)

    def visitActiveSpotEvent(self, ctx):
        if ctx.pokemonRef():
            jugador = obtener_texto(ctx.pokemonRef().player())
            pkmn = obtener_texto(ctx.pokemonRef().pokemon())
            p = self.state.get_or_create_player(jugador)
            if p.active_pokemon != pkmn:
                p.play_active(pkmn)
        return self.visitChildren(ctx)

    def visitRetreatAction(self, ctx):
        if ctx.player():
            jugador = obtener_texto(ctx.player())
            p = self.state.get_or_create_player(jugador)
            if p.active_pokemon:
                p.bench.append(p.active_pokemon)
                p.active_pokemon = None
        return self.visitChildren(ctx)

    def visitAttackAction(self, ctx):
        if ctx.attacker:
            jugador = obtener_texto(ctx.attacker.player())
            ataque = obtener_texto(ctx.attack) if ctx.attack else "Ataque"
            danio = 0
            if ctx.damage:
                try:
                    danio = int(ctx.damage.text)
                except ValueError:
                    danio = 0
            p = self.state.get_or_create_player(jugador)
            p.register_attack(ataque, danio)
        return self.visitChildren(ctx)

    def visitKoEvent(self, ctx):
        if ctx.victim:
            victima_jugador = obtener_texto(ctx.victim.player())
            victima_pkmn = obtener_texto(ctx.victim.pokemon())
            victima = self.state.get_or_create_player(victima_jugador)
            victima.remove_knocked_out(victima_pkmn)

            for nombre, p in self.state.players.items():
                if nombre != victima_jugador:
                    p.register_ko_inflicted()
        return self.visitChildren(ctx)

    def visitPrizeEvent(self, ctx):
        if ctx.player():
            jugador = obtener_texto(ctx.player())
            p = self.state.get_or_create_player(jugador)
            cantidad = 1
            if ctx.count:
                try:
                    cantidad = int(ctx.count.text)
                except ValueError:
                    cantidad = 1
            p.take_prizes(cantidad)
        return self.visitChildren(ctx)

    def visitWinnerDeclaration(self, ctx):
        if ctx.winner:
            self.state.winner = obtener_texto(ctx.winner)
            self.state.conceded = False
        return self.visitChildren(ctx)

    def visitConcedeDeclaration(self, ctx):
        if ctx.winner:
            self.state.winner = obtener_texto(ctx.winner)
            self.state.conceded = True
        return self.visitChildren(ctx)
```

---

### 3.3 Driver de Ejecución (`pokemon/src/analizar_log.py`)

```python
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from error import analizar
from pokemon.src.PokemonLexer import PokemonLexer
from pokemon.src.PokemonParser import PokemonParser
from pokemon.src.visitor import PokemonGameStateVisitor


def main():
    if len(sys.argv) < 2:
        print("Uso: python pokemon/src/analizar_log.py <fichero_de_log.txt>")
        sys.exit(1)

    ruta_log = sys.argv[1]
    if not os.path.isfile(ruta_log):
        print(f"Error: El fichero '{ruta_log}' no existe.")
        sys.exit(1)

    # 1. Parseo con ErrorListener
    arbol, parser, gestor_errores = analizar(ruta_log, PokemonLexer, PokemonParser, "game")

    if gestor_errores.hay_errores():
        print(gestor_errores.informe())
        sys.exit(1)

    # 2. Recorrido del AST con el Visitor
    visitor = PokemonGameStateVisitor()
    arbol.accept(visitor)

    # 3. Presentación del informe
    visitor.state.print_summary()


if __name__ == "__main__":
    main()
```

---

## 4. Claves Técnicas de la Implementación

1. **Problema de espacios en ANTLR**:
   `ctx.getText()` une tokens descartando los espacios (`"MegaLucarioex"`). La función `obtener_texto(nodo)` consulta los índices `start` y `stop` sobre el `InputStream` original, recuperando el nombre auténtico (`"Mega Lucario ex"`).
2. **Nodos individuales vs. Listas en ANTLR Python**:
   Si una regla sintáctica contiene un elemento repetido (ej. `player DREW ... BECAUSE player TOOK ...`), ANTLR devuelve una lista de nodos en vez de un nodo único. `obtener_texto` gestiona polimórficamente ambos casos sin lanzar excepciones.
3. **Mecánica de K.O. y Premios**:
   El evento `victim was Knocked Out!` identifica al Pokémon caído para retirarlo de la mesa de la víctima y suma automáticamente el noqueo a las estadísticas del contrincante. Los premios se restan de 6 hasta llegar a 0.
