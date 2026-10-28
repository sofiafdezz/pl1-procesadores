"""
Visitor de ANTLR4 para la gramática de Pokémon TCG Live.
Apartado 2 (Nivel Avanzado) - Procesadores de Lenguaje 2026

Recorre el AST generado por ANTLR y actualiza la tabla de símbolos (GameState).
Diseñado para funcionar con las etiquetas estándar de reglas acordadas con Luismi.
"""

import sys
import os

try:
    # Cuando build_grammars.sh genera los analizadores en pokemon/src/
    from .PokemonParserVisitor import PokemonParserVisitor
except (ImportError, ModuleNotFoundError):
    # Fallback antes de que la gramática de Luismi esté compilada
    class PokemonParserVisitor:
        def visitChildren(self, node):
            for child in getattr(node, 'children', []) or []:
                child.accept(self)
            return None

from .game_state import GameState


class PokemonGameStateVisitor(PokemonParserVisitor):
    """
    Recorre el AST del log acumulando el estado de la partida turno a turno.
    """
    def __init__(self):
        super().__init__()
        self.state = GameState()

    def get_text(self, ctx) -> str:
        """Helper para extraer texto limpio de un nodo de ANTLR."""
        if ctx is None:
            return ""
        return ctx.getText().strip()

    # --- Bloques principales ---

    def visitGame(self, ctx):
        """Regla raíz: recorre setup y los turnos sucesivos."""
        self.visitChildren(ctx)
        return self.state

    def visitTurnBlock(self, ctx):
        """
        Bloque de inicio de turno:
        'DudeJaden's Turn' -> ctx.PLAYER() o ctx.player
        """
        player_name = None
        if hasattr(ctx, 'PLAYER') and ctx.PLAYER():
            player_name = self.get_text(ctx.PLAYER())
        elif hasattr(ctx, 'player') and ctx.player:
            player_name = self.get_text(ctx.player)
            
        if player_name:
            # Limpiar posible apóstrofe si vino incluido ('DudeJaden's' -> 'DudeJaden')
            player_name = player_name.replace("’s", "").replace("'s", "").strip()
            self.state.set_active_turn(player_name)
            
        return self.visitChildren(ctx)

    # --- Acciones de robo y mano ---

    def visitDrawAction(self, ctx):
        """
        Robo de cartas:
        'DudeJaden drew a card.' o 'DudeJaden drew Riolu.'
        o '- DudeJaden drew 8 cards.' con desglose posterior
        """
        player_node = getattr(ctx, 'player', None) or (ctx.PLAYER() if hasattr(ctx, 'PLAYER') else None)
        player_name = self.get_text(player_node) if player_node else self.state.current_turn_player
        
        if player_name:
            player_name = player_name.replace("’s", "").replace("'s", "").strip()
            player = self.state.get_or_create_player(player_name)
            
            # Si el nodo contiene el nombre específico de la carta
            if hasattr(ctx, 'card') and ctx.card:
                card_name = self.get_text(ctx.card)
                player.add_cards_to_hand([card_name])
            elif hasattr(ctx, 'cardList') and ctx.cardList:
                cards = [self.get_text(c) for c in ctx.cardList]
                player.add_cards_to_hand(cards)

        return self.visitChildren(ctx)

    # --- Posicionamiento y mesa ---

    def visitPlayActiveAction(self, ctx):
        """'DudeJaden played Makuhita to the Active Spot.'"""
        player_name = self.get_text(getattr(ctx, 'player', None)) or self.state.current_turn_player
        pokemon_name = self.get_text(getattr(ctx, 'card', None) or getattr(ctx, 'pokemon', None))
        
        if player_name and pokemon_name:
            player = self.state.get_or_create_player(player_name)
            player.play_active(pokemon_name)
            
        return self.visitChildren(ctx)

    def visitPlayBenchAction(self, ctx):
        """'DudeJaden played Solrock to the Bench.'"""
        player_name = self.get_text(getattr(ctx, 'player', None)) or self.state.current_turn_player
        pokemon_name = self.get_text(getattr(ctx, 'card', None) or getattr(ctx, 'pokemon', None))
        
        if player_name and pokemon_name:
            player = self.state.get_or_create_player(player_name)
            player.play_bench(pokemon_name)
            
        return self.visitChildren(ctx)

    def visitAttachEnergyAction(self, ctx):
        """'DudeJaden attached Rocky Fighting Energy to Riolu on the Bench.'"""
        player_name = self.get_text(getattr(ctx, 'player', None)) or self.state.current_turn_player
        energy_name = self.get_text(getattr(ctx, 'energy', None))
        
        if player_name:
            player = self.state.get_or_create_player(player_name)
            player.energies_attached += 1
            if energy_name:
                player.remove_card_from_hand(energy_name)

        return self.visitChildren(ctx)

    def visitEvolveAction(self, ctx):
        """'DudeJaden evolved Riolu to Mega Lucario ex on the Bench.'"""
        player_name = self.get_text(getattr(ctx, 'player', None)) or self.state.current_turn_player
        base_pkmn = self.get_text(getattr(ctx, 'baseCard', None) or getattr(ctx, 'base', None))
        evolved_pkmn = self.get_text(getattr(ctx, 'evolvedCard', None) or getattr(ctx, 'evolved', None))
        
        if player_name and base_pkmn and evolved_pkmn:
            player = self.state.get_or_create_player(player_name)
            player.evolve_pokemon(base_pkmn, evolved_pkmn)

        return self.visitChildren(ctx)

    def visitSwitchAction(self, ctx):
        """'DudeJaden's Mega Lucario ex was switched with DudeJaden's Makuhita...'"""
        player_name = self.get_text(getattr(ctx, 'player', None)) or self.state.current_turn_player
        new_active = self.get_text(getattr(ctx, 'newActive', None) or getattr(ctx, 'card', None))
        
        if player_name and new_active:
            player = self.state.get_or_create_player(player_name)
            player.switch_pokemon(new_active)

        return self.visitChildren(ctx)

    # --- Combate y K.O. ---

    def visitAttackAction(self, ctx):
        """'DudeJaden's Mega Lucario ex used Aura Jab on DrCompiler’s Makuhita for 130 damage.'"""
        attacker_player = self.get_text(getattr(ctx, 'attackerPlayer', None)) or self.state.current_turn_player
        attack_name = self.get_text(getattr(ctx, 'attack', None))
        
        damage = 0
        damage_node = getattr(ctx, 'damage', None)
        if damage_node:
            dmg_text = self.get_text(damage_node)
            try:
                damage = int(''.join(filter(str.isdigit, dmg_text)))
            except ValueError:
                damage = 0

        if attacker_player:
            player = self.state.get_or_create_player(attacker_player)
            player.register_attack(attack_name, damage)

        return self.visitChildren(ctx)

    def visitKoEvent(self, ctx):
        """'DrCompiler's Makuhita was Knocked Out!'"""
        victim_player = self.get_text(getattr(ctx, 'victimPlayer', None) or getattr(ctx, 'player', None))
        pokemon_name = self.get_text(getattr(ctx, 'pokemon', None))

        if victim_player:
            victim_player = victim_player.replace("’s", "").replace("'s", "").strip()
            # Quitamos el Pokémon derribado de la mesa de la víctima
            victim = self.state.get_or_create_player(victim_player)
            if pokemon_name:
                victim.remove_knocked_out(pokemon_name)

            # Sumamos un KO anotado a los demás jugadores (rivales)
            for name, p in self.state.players.items():
                if name != victim_player:
                    p.register_ko_inflicted()

        return self.visitChildren(ctx)

    def visitPrizeEvent(self, ctx):
        """'DudeJaden took 2 Prize cards.' o 'DudeJaden took a Prize card.'"""
        player_name = self.get_text(getattr(ctx, 'player', None)) or self.state.current_turn_player
        count = 1
        count_node = getattr(ctx, 'count', None)
        if count_node:
            cnt_text = self.get_text(count_node)
            try:
                count = int(''.join(filter(str.isdigit, cnt_text)))
            except ValueError:
                count = 1

        if player_name:
            player = self.state.get_or_create_player(player_name)
            player.take_prizes(count)

        return self.visitChildren(ctx)

    def visitWinnerDeclaration(self, ctx):
        """'All Prize cards taken. DudeJaden wins.'"""
        player_name = self.get_text(getattr(ctx, 'winner', None) or getattr(ctx, 'player', None))
        if player_name:
            self.state.winner = player_name.strip()
            self.state.conceded = False
        return self.visitChildren(ctx)

    def visitConcedeDeclaration(self, ctx):
        """'DrCompiler conceded. DudeJaden wins.'"""
        winner_name = self.get_text(getattr(ctx, 'winner', None))
        if winner_name:
            self.state.winner = winner_name.strip()
            self.state.conceded = True
        return self.visitChildren(ctx)
