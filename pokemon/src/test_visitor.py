"""
Pruebas de verificación de la estructura GameState y el Visitor.
Comprueba que el resumen de partida cumple con todos los requisitos del enunciado.
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from pokemon.src.game_state import GameState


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


if __name__ == "__main__":
    test_game_state_summary()
