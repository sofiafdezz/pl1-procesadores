"""
Visitor de ANTLR4 para la gramática de Pokémon TCG Live.
Apartado 2 (Nivel Avanzado) - Procesadores de Lenguaje 2026

Recorre el AST generado por ANTLR y actualiza la tabla de símbolos (GameState).
Conectado a la gramática Pokemon.g4 de Luismi.
"""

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
    """Extrae el texto de un nodo o del primer elemento si es una lista."""
    if nodo is None:
        return ""
    if isinstance(nodo, list):
        if not nodo:
            return ""
        nodo = nodo[0]
    return texto(nodo)


class PokemonGameStateVisitor(PokemonVisitor):
    """
    Recorre el AST del log acumulando el estado de la partida turno a turno.
    """
    def __init__(self):
        super().__init__()
        self.state = GameState()
        self.last_card_receiver = None  # Para asociar listas • carta1, carta2...

    # --- Raíz y Fases ---

    def visitGame(self, ctx):
        self.visitChildren(ctx)
        return self.state

    def visitTurnBlock(self, ctx):
        """Cabecera 'X's Turn'"""
        if ctx.player():
            jugador = obtener_texto(ctx.player())
            self.state.set_active_turn(jugador)
            self.last_card_receiver = jugador
        return self.visitChildren(ctx)

    def visitSetupBlock(self, ctx):
        """Fase inicial de colocación y manos de apertura."""
        self.state.current_turn_player = None
        return self.visitChildren(ctx)

    # --- Robos y Gestión de Mano ---

    def visitDrawAction(self, ctx):
        """
        'DudeJaden drew a card.' / 'DudeJaden drew Riolu.' /
        'DrCompiler drew 8 cards.' (seguido de lista en sub-línea)
        """
        jugador_ctx = ctx.drawer if getattr(ctx, "drawer", None) else ctx.player()
        if jugador_ctx:
            jugador = obtener_texto(jugador_ctx)
            self.last_card_receiver = jugador
            p = self.state.get_or_create_player(jugador)

            # Si se menciona la carta concreta ("drew Riolu.")
            if ctx.card():
                nombre_carta = obtener_texto(ctx.card())
                p.add_cards_to_hand([nombre_carta])
        return self.visitChildren(ctx)

    def visitDrawToBenchAction(self, ctx):
        """'player drew (count=NUMBER cards and played them | card and played it) to the Bench.'"""
        if ctx.player():
            jugador = obtener_texto(ctx.player())
            self.last_card_receiver = jugador
            p = self.state.get_or_create_player(jugador)
            if ctx.card():
                p.play_bench(obtener_texto(ctx.card()))
        return self.visitChildren(ctx)

    def visitCardListItem(self, ctx):
        """
        Listas con viñeta (• Basic Fighting Energy, Makuhita, ...)
        provenientes de un robo o revelación anterior.
        """
        destinatario = self.last_card_receiver or self.state.current_turn_player
        if destinatario and ctx.cardList():
            cartas = [obtener_texto(c) for c in ctx.cardList().card()]
            p = self.state.get_or_create_player(destinatario)
            p.add_cards_to_hand(cartas)
        return self.visitChildren(ctx)

    def visitHandAddAction(self, ctx):
        """'card was added to player's hand.'"""
        if ctx.player():
            jugador = obtener_texto(ctx.player())
            p = self.state.get_or_create_player(jugador)
            if ctx.card():
                p.add_cards_to_hand([obtener_texto(ctx.card())])
        return self.visitChildren(ctx)

    def visitMoveToHandAction(self, ctx):
        """'player moved pokemonRef to their hand.'"""
        if ctx.pokemonRef():
            jugador = obtener_texto(ctx.pokemonRef().player())
            pkmn = obtener_texto(ctx.pokemonRef().pokemon())
            p = self.state.get_or_create_player(jugador)
            p.move_pokemon_to_hand(pkmn)
        return self.visitChildren(ctx)

    def visitDiscardAction(self, ctx):
        """'player discarded (count=NUMBER cards | card).'"""
        if ctx.player() and ctx.card():
            jugador = obtener_texto(ctx.player())
            p = self.state.get_or_create_player(jugador)
            p.remove_card_from_hand(obtener_texto(ctx.card()))
        return self.visitChildren(ctx)

    # --- Puesta en Juego y Campo de Batalla ---

    def visitPlayActiveAction(self, ctx):
        """'X played Card to the Active Spot.'"""
        if ctx.player() and ctx.card():
            jugador = obtener_texto(ctx.player())
            pkmn = obtener_texto(ctx.card())
            p = self.state.get_or_create_player(jugador)
            p.play_active(pkmn)
        return self.visitChildren(ctx)

    def visitPlayBenchAction(self, ctx):
        """'X played Card to the Bench.'"""
        if ctx.player() and ctx.card():
            jugador = obtener_texto(ctx.player())
            pkmn = obtener_texto(ctx.card())
            p = self.state.get_or_create_player(jugador)
            p.play_bench(pkmn)
        return self.visitChildren(ctx)

    def visitPlayTrainerAction(self, ctx):
        """'X played Card.' (Entrenador, Objeto, Partidario)"""
        if ctx.player() and ctx.card():
            jugador = obtener_texto(ctx.player())
            carta = obtener_texto(ctx.card())
            p = self.state.get_or_create_player(jugador)
            p.remove_card_from_hand(carta)
        return self.visitChildren(ctx)

    def visitPlayStadiumAction(self, ctx):
        """'X played Card to the Stadium spot.'"""
        if ctx.player() and ctx.card():
            jugador = obtener_texto(ctx.player())
            carta = obtener_texto(ctx.card())
            p = self.state.get_or_create_player(jugador)
            p.remove_card_from_hand(carta)
        return self.visitChildren(ctx)

    def visitAttachEnergyAction(self, ctx):
        """'player attached energy=card to target=pokemon...'"""
        if ctx.player():
            jugador = obtener_texto(ctx.player())
            p = self.state.get_or_create_player(jugador)
            p.energies_attached += 1
            if ctx.energy:
                p.remove_card_from_hand(obtener_texto(ctx.energy))
        return self.visitChildren(ctx)

    def visitEvolveAction(self, ctx):
        """'player evolved base=pokemon to evolved=pokemon...'"""
        if ctx.player() and ctx.base and ctx.evolved:
            jugador = obtener_texto(ctx.player())
            base_pkmn = obtener_texto(ctx.base)
            evolved_pkmn = obtener_texto(ctx.evolved)
            p = self.state.get_or_create_player(jugador)
            p.evolve_pokemon(base_pkmn, evolved_pkmn)
        return self.visitChildren(ctx)

    def visitDevolveAction(self, ctx):
        """'player devolved evolved=pokemonRef to base=pokemon...'"""
        if ctx.evolved and ctx.base:
            jugador = obtener_texto(ctx.evolved.player())
            evolved_pkmn = obtener_texto(ctx.evolved.pokemon())
            base_pkmn = obtener_texto(ctx.base)
            p = self.state.get_or_create_player(jugador)
            p.devolve_pokemon(evolved_pkmn, base_pkmn)
        return self.visitChildren(ctx)

    def visitSwitchAction(self, ctx):
        """'newActive=pokemonRef was switched with previous=pokemonRef...'"""
        if ctx.newActive:
            jugador = obtener_texto(ctx.newActive.player())
            nuevo_activo = obtener_texto(ctx.newActive.pokemon())
            p = self.state.get_or_create_player(jugador)
            p.switch_pokemon(nuevo_activo)
        return self.visitChildren(ctx)

    def visitActiveSpotEvent(self, ctx):
        """'pokemonRef is now in the Active Spot.'"""
        if ctx.pokemonRef():
            jugador = obtener_texto(ctx.pokemonRef().player())
            pkmn = obtener_texto(ctx.pokemonRef().pokemon())
            p = self.state.get_or_create_player(jugador)
            if p.active_pokemon != pkmn:
                p.play_active(pkmn)
        return self.visitChildren(ctx)

    def visitRetreatAction(self, ctx):
        """'player retreated pokemon to the Bench.'"""
        if ctx.player():
            jugador = obtener_texto(ctx.player())
            p = self.state.get_or_create_player(jugador)
            if p.active_pokemon:
                p.bench.append(p.active_pokemon)
                p.active_pokemon = None
        return self.visitChildren(ctx)

    # --- Combate, K.O. y Daño ---

    def visitAttackAction(self, ctx):
        """'attacker=pokemonRef used attack=move on victim=pokemonRef for damage=NUMBER damage.'"""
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
        """'victim=pokemonRef was Knocked Out!'"""
        if ctx.victim:
            victima_jugador = obtener_texto(ctx.victim.player())
            victima_pkmn = obtener_texto(ctx.victim.pokemon())
            victima = self.state.get_or_create_player(victima_jugador)
            victima.remove_knocked_out(victima_pkmn)

            # Sumar KO causado a los contrincantes
            for nombre, p in self.state.players.items():
                if nombre != victima_jugador:
                    p.register_ko_inflicted()
        return self.visitChildren(ctx)

    def visitPrizeEvent(self, ctx):
        """'player took (A | count=NUMBER) Prize cards.'"""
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

    # --- Fin de Partida ---

    def visitWinnerDeclaration(self, ctx):
        """'All Prize cards taken. winner=player wins.'"""
        if ctx.winner:
            self.state.winner = obtener_texto(ctx.winner)
            self.state.conceded = False
        return self.visitChildren(ctx)

    def visitConcedeDeclaration(self, ctx):
        """'player conceded. winner=player wins.'"""
        if ctx.winner:
            self.state.winner = obtener_texto(ctx.winner)
            self.state.conceded = True
        return self.visitChildren(ctx)

