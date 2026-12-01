"""
Módulo de Estado de Partida (Simulacro de Tabla de Símbolos)
Apartado 2 (Nivel Avanzado) - Procesadores de Lenguaje 2026

Mantiene el estado turno a turno de la partida de Pokémon TCG Live:
- Pokémon activo y banca de cada jugador.
- Cartas de premio restantes (inician en 6).
- Cartas en mano (número total y desglose de nombres).
- K.O.s infligidos por cada jugador.
- Daño total acumulado por cada jugador.
- Estadísticas adicionales (evoluciones, energías unidas, ataques realizados).
"""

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
    
    # Estadísticas extra para valoración positiva (Nivel Avanzado)
    attacks_used: List[str] = field(default_factory=list)
    energies_attached: int = 0
    evolutions_performed: int = 0

    def add_cards_to_hand(self, card_names: List[str]) -> None:
        """Añade cartas a la mano del jugador."""
        self.hand.extend(card_names)

    def remove_card_from_hand(self, card_name: str) -> bool:
        """Descarta o juega una carta de la mano si está presente."""
        if card_name in self.hand:
            self.hand.remove(card_name)
            return True
        return False

    def play_active(self, pokemon_name: str) -> None:
        """Coloca un Pokémon en el Puesto Activo."""
        self.remove_card_from_hand(pokemon_name)
        self.active_pokemon = pokemon_name

    def play_bench(self, pokemon_name: str) -> None:
        """Coloca un Pokémon en la Banca."""
        self.remove_card_from_hand(pokemon_name)
        self.bench.append(pokemon_name)

    def evolve_pokemon(self, base_name: str, evolved_name: str) -> None:
        """Evoluciona un Pokémon activo o de banca."""
        self.remove_card_from_hand(evolved_name)
        self.evolutions_performed += 1
        if self.active_pokemon == base_name:
            self.active_pokemon = evolved_name
        elif base_name in self.bench:
            idx = self.bench.index(base_name)
            self.bench[idx] = evolved_name

    def devolve_pokemon(self, evolved_name: str, base_name: str) -> None:
        """Desevoluciona un Pokémon activo o de banca devolviendo la evolución a la mano."""
        if self.active_pokemon == evolved_name:
            self.active_pokemon = base_name
            self.hand.append(evolved_name)
        elif evolved_name in self.bench:
            idx = self.bench.index(evolved_name)
            self.bench[idx] = base_name
            self.hand.append(evolved_name)

    def move_pokemon_to_hand(self, pokemon_name: str) -> None:
        """Retira un Pokémon del campo (activo o banca) y lo añade a la mano."""
        if self.active_pokemon == pokemon_name:
            self.active_pokemon = None
            self.hand.append(pokemon_name)
        elif pokemon_name in self.bench:
            self.bench.remove(pokemon_name)
            self.hand.append(pokemon_name)

    def switch_pokemon(self, bench_pokemon: str) -> None:
        """Intercambia el Pokémon activo con uno de la banca."""
        if bench_pokemon in self.bench and self.active_pokemon:
            old_active = self.active_pokemon
            idx = self.bench.index(bench_pokemon)
            self.bench[idx] = old_active
            self.active_pokemon = bench_pokemon

    def register_attack(self, attack_name: str, damage: int) -> None:
        """Registra un ataque realizado y acumula el daño infligido."""
        self.attacks_used.append(attack_name)
        self.total_damage_dealt += damage

    def register_ko_inflicted(self) -> None:
        """Registra que este jugador ha noqueado a un Pokémon rival."""
        self.kos_scored += 1

    def take_prizes(self, count: int = 1) -> None:
        """Resta cartas de premio restantes."""
        self.prizes_remaining = max(0, self.prizes_remaining - count)

    def remove_knocked_out(self, pokemon_name: str) -> None:
        """Elimina un Pokémon derribado de la mesa."""
        if self.active_pokemon == pokemon_name:
            self.active_pokemon = None
        elif pokemon_name in self.bench:
            self.bench.remove(pokemon_name)


@dataclass
class GameState:
    """Estado global de la partida recorrido por el Visitor."""
    players: Dict[str, PlayerState] = field(default_factory=dict)
    current_turn_player: Optional[str] = None
    turn_count: int = 0
    winner: Optional[str] = None
    conceded: bool = False

    def get_or_create_player(self, name: str) -> PlayerState:
        """Obtiene el estado de un jugador o lo crea si no existe."""
        clean_name = name.strip()
        if clean_name not in self.players:
            self.players[clean_name] = PlayerState(name=clean_name)
        return self.players[clean_name]

    def set_active_turn(self, player_name: str) -> None:
        """Avanza al siguiente turno y actualiza el jugador activo."""
        self.current_turn_player = player_name.strip()
        self.turn_count += 1
        # Aseguramos que el jugador existe en el mapa
        self.get_or_create_player(self.current_turn_player)

    def print_summary(self) -> None:
        """Imprime por pantalla el informe final de partida exigido en el nivel avanzado."""
        print("\n" + "=" * 65)
        print("          RESUMEN DE LA PARTIDA — POKÉMON TCG LIVE")
        print("=" * 65)
        
        # Resultado global
        if self.winner:
            motivo = " (por concesión)" if self.conceded else " (todos los premios tomados)"
            print(f"  GANADOR:             {self.winner}{motivo}")
        else:
            print("  GANADOR:             Partida no concluida o empate")
            
        print(f"  TURNOS JUGADOS:      {self.turn_count}")
        print("-" * 65)

        # Detalle de cada jugador
        for name, p in self.players.items():
            print(f"\n  JUGADOR: {name.upper()}")
            print(f"     • Pokémon Activo:        {p.active_pokemon or 'Ninguno / K.O.'}")
            bench_str = ", ".join(p.bench) if p.bench else "Vacía"
            print(f"     • Banca ({len(p.bench)} Pokémon):       {bench_str}")
            print(f"     • Premios restantes:     {p.prizes_remaining} / 6")
            print(f"     • Pokémon rivales K.O.:  {p.kos_scored}")
            print(f"     • Daño total infligido:  {p.total_damage_dealt} HP")
            print(f"     • Energías unidas:       {p.energies_attached}")
            print(f"     • Evoluciones:           {p.evolutions_performed}")
            
            # Desglose de cartas en mano (número y nombres)
            print(f"     • Cartas en mano ({len(p.hand)}):")
            if p.hand:
                # Agrupamos conteo de cartas duplicadas para lectura más limpia
                conteo_cartas: Dict[str, int] = {}
                for c in p.hand:
                    conteo_cartas[c] = conteo_cartas.get(c, 0) + 1
                for c_name, count in sorted(conteo_cartas.items()):
                    cant = f" x{count}" if count > 1 else ""
                    print(f"         - {c_name}{cant}")
            else:
                print("         (Mano vacía o no revelada en el log)")

        print("\n" + "=" * 65 + "\n")
