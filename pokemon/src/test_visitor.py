"""
Pruebas de verificación de la estructura GameState y el Visitor.
Comprueba que el resumen de partida cumple con todos los requisitos del enunciado.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from error import analizar
from pokemon.src.PokemonLexer import PokemonLexer
from pokemon.src.PokemonParser import PokemonParser
from pokemon.src.game_state import GameState
from pokemon.src.visitor import PokemonGameStateVisitor


def test_game_state_summary():
    state = GameState()
    
    # Simulación de eventos
    state.set_active_turn("DudeJaden")
    jaden = state.get_or_create_player("DudeJaden")
    compiler = state.get_or_create_player("DrCompiler")

    # Manos iniciales y juego a mesa
    jaden.add_cards_to_hand(["Makuhita", "Solrock", "Riolu", "Fighting Gong"])
    compiler.add_cards_to_hand(["Makuhita", "Okidogi", "Basic Fighting Energy"])

    jaden.play_active("Makuhita")
    jaden.play_bench("Solrock")
    compiler.play_active("Makuhita")
    compiler.play_bench("Okidogi")

    # Turno 2
    state.set_active_turn("DrCompiler")
    compiler.energies_attached += 1

    # Turno 3 - Combate y K.O.
    state.set_active_turn("DudeJaden")
    jaden.evolve_pokemon("Riolu", "Mega Lucario ex")
    jaden.register_attack("Aura Jab", 130)
    compiler.remove_knocked_out("Makuhita")
    jaden.register_ko_inflicted()
    jaden.take_prizes(1)

    # Fin de partida
    state.winner = "DudeJaden"

    print("--- Probando impresión del resumen ---")
    state.print_summary()
    
    assert state.winner == "DudeJaden"
    assert state.turn_count == 3
    assert jaden.kos_scored == 1
    assert jaden.total_damage_dealt == 130
    assert jaden.prizes_remaining == 5
    assert "Solrock" in jaden.bench
    print("✅ Todas las aserciones de GameState pasaron con éxito.")


def test_visitor_real_log():
    """Prueba de integración: parsea un log real y verifica el estado extraído por el Visitor."""
    raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
    log_path = os.path.join(raiz, "logs", "DrCompiler_Log_1.txt")
    arbol, _, errores = analizar(log_path, PokemonLexer, PokemonParser, "game")
    assert not errores.hay_errores(), f"Errores al parsear {log_path}: {errores.informe()}"

    visitor = PokemonGameStateVisitor()
    state = arbol.accept(visitor)

    assert state.winner == "DrCompiler"
    assert state.turn_count == 10
    assert "DrCompiler" in state.players and "DudeJaden" in state.players
    assert state.players["DrCompiler"].prizes_remaining == 0
    assert state.players["DrCompiler"].total_damage_dealt == 860
    assert state.players["DudeJaden"].total_damage_dealt == 630
    print("✅ Prueba de integración del Visitor sobre DrCompiler_Log_1.txt superada.")


if __name__ == "__main__":
    test_game_state_summary()
    test_visitor_real_log()
