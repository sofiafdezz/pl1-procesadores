"""
Traductor narrativo de logs de Pokémon TCG Live a crónica deportiva en castellano.
Apartado 2 (PL2 - Niveles Básico y Medio) - Procesadores de Lenguaje 2026

Características:
- Estilo: Crónica periodística (pasado, tercera persona, castellano).
- Semilla determinista (--seed) para reproducibilidad y variación léxica sin repeticiones cercanas.
- Agrupación de acciones consecutivas (banca, descartes, premios añadidos a la mano) y omisión de ruido.
- Sensibilidad al estado de la partida (reutiliza GameState de PL1: premios restantes, daño, turnos).
"""

import random
from dataclasses import dataclass, field
from typing import List, Optional

try:
    from pokemon.src.PokemonVisitor import PokemonVisitor
except (ImportError, ModuleNotFoundError):
    from PokemonVisitor import PokemonVisitor

from pokemon.src.game_state import GameState
from pokemon.src.nombres import texto


def _txt(nodo) -> str:
    if nodo is None:
        return ""
    if isinstance(nodo, list):
        return texto(nodo[0]) if nodo else ""
    return texto(nodo)


def _enumerar(elementos: List[str]) -> str:
    """Une una lista con comas y 'y'/'e' según fonética castellana."""
    if not elementos:
        return ""
    if len(elementos) == 1:
        return elementos[0]
    ultimo = elementos[-1]
    conj = " e " if ultimo.lstrip().lower().startswith(("i", "hi")) else " y "
    return ", ".join(elementos[:-1]) + conj + ultimo


def _num_cartas(n: int) -> str:
    """Concordancia de número y género para cartas."""
    if n == 1:
        return "una carta"
    return f"{n} cartas"


def _num_premios(n: int) -> str:
    """Concordancia de número para cartas de premio."""
    if n == 1:
        return "una carta de premio"
    return f"{n} cartas de premio"


@dataclass
class EventoNarrativo:
    """Unidad atómica extraída del AST antes de ser agrupada y redactada."""
    tipo: str
    jugador: str = ""
    datos: dict = field(default_factory=dict)


class CronicaVisitor(PokemonVisitor):
    """
    Recorre el AST del log de Pokémon TCG Live, mantiene el GameState de la partida
    y genera una crónica en prosa con introducción, un párrafo por turno y cierre.
    """

    def __init__(self, seed: int = 42):
        super().__init__()
        self.rng = random.Random(seed)
        self.state = GameState()
        self._ultimas_plantillas: dict[str, int] = {}
        self._last_card_receiver: Optional[str] = None
        self._just_took_prize: Optional[str] = None

        # Acumuladores narrativos
        self._eventos_setup: List[EventoNarrativo] = []
        self._turnos: List[tuple[str, int, List[EventoNarrativo]]] = []
        self._eventos_actuales: List[EventoNarrativo] = self._eventos_setup
        self._cierre_evento: Optional[EventoNarrativo] = None

        # Detalles del setup
        self._ganador_moneda: Optional[str] = None
        self._quien_empieza: Optional[str] = None
        self._activos_iniciales: dict[str, str] = {}
        self._banca_inicial: dict[str, List[str]] = {}
        self._mulligans: dict[str, int] = {}

    # ---------------- selección sin repetición cercana ----------------

    def _elegir(self, categoria: str, opciones: List[str]) -> str:
        """Elige una plantilla evitando repetir la inmediatamente anterior de la misma categoría."""
        if len(opciones) == 1:
            return opciones[0]
        anterior = self._ultimas_plantillas.get(categoria, -1)
        indices = [i for i in range(len(opciones)) if i != anterior]
        idx = self.rng.choice(indices)
        self._ultimas_plantillas[categoria] = idx
        return opciones[idx]

    def _ordinal_masculino(self, num_jugador: int) -> str:
        ordinales = {
            1: "primer", 2: "segundo", 3: "tercer", 4: "cuarto",
            5: "quinto", 6: "sexto", 7: "séptimo", 8: "octavo",
            9: "noveno", 10: "décimo"
        }
        return ordinales.get(num_jugador, f"{num_jugador}º")

    def _ordinal_femenino(self, num_jugador: int) -> str:
        ordinales = {
            1: "primera", 2: "segunda", 3: "tercera", 4: "cuarta",
            5: "quinta", 6: "sexta", 7: "séptima", 8: "octava",
            9: "novena", 10: "décima"
        }
        return ordinales.get(num_jugador, f"{num_jugador}ª")

    # ---------------- recorrido del AST ----------------

    def visitGame(self, ctx):
        self.visitChildren(ctx)
        return self.construir_cronica()

    def visitSetupBlock(self, ctx):
        self.state.current_turn_player = None
        self._eventos_actuales = self._eventos_setup
        return self.visitChildren(ctx)

    def visitTurnBlock(self, ctx):
        jugador = _txt(ctx.player())
        self.state.set_active_turn(jugador)
        self._last_card_receiver = jugador
        self._just_took_prize = None

        turno_jugador = sum(1 for j, _, _ in self._turnos if j == jugador) + 1
        lista_eventos: List[EventoNarrativo] = []
        self._turnos.append((jugador, turno_jugador, lista_eventos))
        self._eventos_actuales = lista_eventos
        return self.visitChildren(ctx)

    # --- Setup y turno ---

    def visitCoinTossAction(self, ctx):
        jugador = _txt(ctx.player())
        self.state.get_or_create_player(jugador)
        self._ganador_moneda = jugador
        return self.visitChildren(ctx)

    def visitDecideFirstAction(self, ctx):
        jugador = _txt(ctx.player())
        self.state.get_or_create_player(jugador)
        if ctx.FIRST():
            self._quien_empieza = jugador
        else:
            for nombre in self.state.players:
                if nombre != jugador:
                    self._quien_empieza = nombre
        return self.visitChildren(ctx)

    def visitMulliganAction(self, ctx):
        jugador = _txt(ctx.player())
        self.state.get_or_create_player(jugador)
        cant = int(ctx.NUMBER().getText()) if ctx.NUMBER() else 1
        self._mulligans[jugador] = self._mulligans.get(jugador, 0) + cant
        return self.visitChildren(ctx)

    def visitTimeoutEvent(self, ctx):
        jugador = _txt(ctx.player())
        self._eventos_actuales.append(EventoNarrativo("timeout", jugador))
        return self.visitChildren(ctx)

    # --- Robos ---

    def visitDrawAction(self, ctx):
        jugador_ctx = ctx.drawer if getattr(ctx, "drawer", None) else ctx.player()
        jugador = _txt(jugador_ctx)
        self._last_card_receiver = jugador
        p = self.state.get_or_create_player(jugador)

        # Ignorar el robo inicial de 7 cartas en el setup para no saturar la introducción
        if ctx.FOR() and ctx.OPENING():
            return self.visitChildren(ctx)

        if ctx.card():
            carta = _txt(ctx.card())
            p.add_cards_to_hand([carta])
            self._eventos_actuales.append(EventoNarrativo("draw_named", jugador, {"carta": carta}))
        else:
            cant = int(ctx.count.text) if getattr(ctx, "count", None) else 1
            mulligan = bool(getattr(ctx, "mulliganPlayer", None))
            if self.state.current_turn_player is not None:
                self._eventos_actuales.append(
                    EventoNarrativo("draw_count", jugador, {"count": cant, "mulligan": mulligan})
                )
        return self.visitChildren(ctx)

    def visitDrawToBenchAction(self, ctx):
        jugador = _txt(ctx.player())
        p = self.state.get_or_create_player(jugador)
        if ctx.card():
            pkmn = _txt(ctx.card())
            p.play_bench(pkmn)
            self._eventos_actuales.append(EventoNarrativo("bench", jugador, {"pokemon": pkmn}))
        else:
            cant = int(ctx.count.text) if getattr(ctx, "count", None) else 1
            self._eventos_actuales.append(EventoNarrativo("draw_bench_count", jugador, {"count": cant}))
        return self.visitChildren(ctx)

    def visitCardListItem(self, ctx):
        dest = self._last_card_receiver or self.state.current_turn_player
        if dest and ctx.cardList():
            cartas = [_txt(c) for c in ctx.cardList().card()]
            self.state.get_or_create_player(dest).add_cards_to_hand(cartas)
        return self.visitChildren(ctx)

    def visitHandAddAction(self, ctx):
        jugador = _txt(ctx.player())
        p = self.state.get_or_create_player(jugador)
        if ctx.card():
            carta = _txt(ctx.card())
            p.add_cards_to_hand([carta])
            self._eventos_actuales.append(EventoNarrativo("hand_add", jugador, {"carta": carta}))
        else:
            # Si ocurre justo tras tomar premio, es redundante y se omite para mayor naturalidad
            if self._just_took_prize != jugador:
                self._eventos_actuales.append(EventoNarrativo("hand_add", jugador, {"carta": None}))
        self._just_took_prize = None
        return self.visitChildren(ctx)

    # --- Puesta en juego ---

    def visitPlayActiveAction(self, ctx):
        jugador = _txt(ctx.player())
        pkmn = _txt(ctx.card())
        self.state.get_or_create_player(jugador).play_active(pkmn)
        if self.state.current_turn_player is None:
            self._activos_iniciales[jugador] = pkmn
        else:
            self._eventos_actuales.append(EventoNarrativo("play_active", jugador, {"pokemon": pkmn}))
        return self.visitChildren(ctx)

    def visitPlayBenchAction(self, ctx):
        jugador = _txt(ctx.player())
        pkmn = _txt(ctx.card())
        self.state.get_or_create_player(jugador).play_bench(pkmn)
        if self.state.current_turn_player is None:
            self._banca_inicial.setdefault(jugador, []).append(pkmn)
        else:
            self._eventos_actuales.append(EventoNarrativo("bench", jugador, {"pokemon": pkmn}))
        return self.visitChildren(ctx)

    def visitPlayStadiumAction(self, ctx):
        jugador = _txt(ctx.player())
        carta = _txt(ctx.card())
        self.state.get_or_create_player(jugador).remove_card_from_hand(carta)
        self._eventos_actuales.append(EventoNarrativo("stadium", jugador, {"carta": carta}))
        return self.visitChildren(ctx)

    def visitPlayTrainerAction(self, ctx):
        jugador = _txt(ctx.player())
        carta = _txt(ctx.card())
        self.state.get_or_create_player(jugador).remove_card_from_hand(carta)
        self._eventos_actuales.append(EventoNarrativo("trainer", jugador, {"carta": carta}))
        return self.visitChildren(ctx)

    def visitCardActivatedEvent(self, ctx):
        carta = _txt(ctx.card())
        jugador = self.state.current_turn_player or ""
        self._eventos_actuales.append(EventoNarrativo("activated", jugador, {"carta": carta}))
        return self.visitChildren(ctx)

    # --- Energía y evolución ---

    def visitAttachEnergyAction(self, ctx):
        jugador = _txt(ctx.player())
        energia = _txt(ctx.energy)
        objetivo = _txt(ctx.target)
        en_activo = bool(ctx.ACTIVE())
        p = self.state.get_or_create_player(jugador)
        p.energies_attached += 1
        p.remove_card_from_hand(energia)
        self._eventos_actuales.append(
            EventoNarrativo("energy", jugador, {"energia": energia, "objetivo": objetivo, "activo": en_activo})
        )
        return self.visitChildren(ctx)

    def visitEvolveAction(self, ctx):
        jugador = _txt(ctx.player())
        base = _txt(ctx.base)
        evo = _txt(ctx.evolved)
        en_activo = bool(ctx.ACTIVE())
        self.state.get_or_create_player(jugador).evolve_pokemon(base, evo)
        self._eventos_actuales.append(
            EventoNarrativo("evolve", jugador, {"base": base, "evo": evo, "activo": en_activo})
        )
        return self.visitChildren(ctx)

    def visitDevolveAction(self, ctx):
        jugador = _txt(ctx.evolved.player())
        evo = _txt(ctx.evolved.pokemon())
        base = _txt(ctx.base)
        self.state.get_or_create_player(jugador).devolve_pokemon(evo, base)
        self._eventos_actuales.append(EventoNarrativo("devolve", jugador, {"evo": evo, "base": base}))
        return self.visitChildren(ctx)

    # --- Cambios de activo ---

    def visitSwitchAction(self, ctx):
        jugador = _txt(ctx.newActive.player())
        nuevo = _txt(ctx.newActive.pokemon())
        anterior = _txt(ctx.previous.pokemon())
        self.state.get_or_create_player(jugador).switch_pokemon(nuevo)
        self._eventos_actuales.append(
            EventoNarrativo("switch", jugador, {"nuevo": nuevo, "anterior": anterior})
        )
        return self.visitChildren(ctx)

    def visitActiveSpotEvent(self, ctx):
        jugador = _txt(ctx.pokemonRef().player())
        pkmn = _txt(ctx.pokemonRef().pokemon())
        p = self.state.get_or_create_player(jugador)
        ya_estaba = (p.active_pokemon == pkmn)
        if not ya_estaba:
            p.play_active(pkmn)
            if not (self._eventos_actuales and self._eventos_actuales[-1].tipo == "switch"
                    and self._eventos_actuales[-1].datos.get("nuevo") == pkmn):
                self._eventos_actuales.append(EventoNarrativo("promote", jugador, {"pokemon": pkmn}))
        return self.visitChildren(ctx)

    def visitRetreatAction(self, ctx):
        jugador = _txt(ctx.player())
        pkmn = _txt(ctx.pokemon())
        p = self.state.get_or_create_player(jugador)
        if p.active_pokemon:
            p.bench.append(p.active_pokemon)
            p.active_pokemon = None
        self._eventos_actuales.append(EventoNarrativo("retreat", jugador, {"pokemon": pkmn}))
        return self.visitChildren(ctx)

    # --- Combate, daño, KO y premios ---

    def visitAttackAction(self, ctx):
        jugador = _txt(ctx.attacker.player())
        atacante = _txt(ctx.attacker.pokemon())
        ataque = _txt(ctx.attack)
        victima = _txt(ctx.victim.pokemon()) if ctx.victim else ""
        rival = _txt(ctx.victim.player()) if ctx.victim else ""
        danio = int(ctx.damage.text) if ctx.damage else 0

        self.state.get_or_create_player(jugador).register_attack(ataque, danio)
        self._eventos_actuales.append(
            EventoNarrativo("attack", jugador, {
                "atacante": atacante,
                "ataque": ataque,
                "victima": victima,
                "rival": rival,
                "danio": danio,
                "desglose": []
            })
        )
        return self.visitChildren(ctx)

    def visitBreakdownItem(self, ctx):
        if ctx.breakdownLine() and self._eventos_actuales:
            ultimo = self._eventos_actuales[-1]
            if ultimo.tipo == "attack":
                etiqueta = _txt(ctx.breakdownLine().breakdownLabel()).strip()
                puntos = int(ctx.breakdownLine().NUMBER().getText())
                ultimo.datos["desglose"].append((etiqueta, puntos))
        return self.visitChildren(ctx)

    def visitDamageTakenAction(self, ctx):
        jugador = _txt(ctx.pokemonRef().player())
        pkmn = _txt(ctx.pokemonRef().pokemon())
        danio = int(ctx.damage.text)
        if self._eventos_actuales and self._eventos_actuales[-1].tipo == "attack":
            if self._eventos_actuales[-1].datos.get("danio") == danio:
                return self.visitChildren(ctx)
        self._eventos_actuales.append(
            EventoNarrativo("damage_taken", jugador, {"pokemon": pkmn, "danio": danio})
        )
        return self.visitChildren(ctx)

    def visitDamageCountersAction(self, ctx):
        jugador = _txt(ctx.player())
        contadores = int(ctx.counters.text)
        rival = _txt(ctx.pokemonRef().player())
        pkmn = _txt(ctx.pokemonRef().pokemon())
        self._eventos_actuales.append(
            EventoNarrativo("counters", jugador, {"contadores": contadores, "rival": rival, "pokemon": pkmn})
        )
        return self.visitChildren(ctx)

    def visitDamagePreventedEvent(self, ctx):
        pkmn = _txt(ctx.pokemon())
        self._eventos_actuales.append(
            EventoNarrativo("prevented", self.state.current_turn_player or "", {"pokemon": pkmn})
        )
        return self.visitChildren(ctx)

    def visitCoinFlipResult(self, ctx):
        jugador = _txt(ctx.player())
        cara = bool(ctx.HEADS())
        self._eventos_actuales.append(EventoNarrativo("coin_result", jugador, {"cara": cara}))
        return self.visitChildren(ctx)

    def visitKoEvent(self, ctx):
        victima_jugador = _txt(ctx.victim.player())
        victima_pkmn = _txt(ctx.victim.pokemon())
        self.state.get_or_create_player(victima_jugador).remove_knocked_out(victima_pkmn)

        atacante_jugador = ""
        for nombre, p in self.state.players.items():
            if nombre != victima_jugador:
                p.register_ko_inflicted()
                atacante_jugador = nombre

        self._eventos_actuales.append(
            EventoNarrativo("ko", atacante_jugador, {"victima": victima_pkmn, "rival": victima_jugador})
        )
        return self.visitChildren(ctx)

    def visitPrizeEvent(self, ctx):
        jugador = _txt(ctx.player())
        cant = int(ctx.count.text) if getattr(ctx, "count", None) else 1
        p = self.state.get_or_create_player(jugador)
        p.take_prizes(cant)
        self._just_took_prize = jugador

        self._eventos_actuales.append(
            EventoNarrativo("prize", jugador, {
                "count": cant,
                "restantes": p.prizes_remaining,
                "premios_tomados": 6 - p.prizes_remaining
            })
        )
        return self.visitChildren(ctx)

    # --- Mazo, descarte y fin de partida ---

    def visitMoveToHandAction(self, ctx):
        jugador = _txt(ctx.pokemonRef().player())
        pkmn = _txt(ctx.pokemonRef().pokemon())
        self.state.get_or_create_player(jugador).move_pokemon_to_hand(pkmn)
        self._eventos_actuales.append(EventoNarrativo("to_hand", jugador, {"pokemon": pkmn}))
        return self.visitChildren(ctx)

    def visitMoveToPrizesAction(self, ctx):
        jugador = _txt(ctx.player()[0]) if isinstance(ctx.player(), list) else _txt(ctx.player())
        cant = int(ctx.count.text)
        self._eventos_actuales.append(EventoNarrativo("to_prizes", jugador, {"count": cant}))
        return self.visitChildren(ctx)

    def visitPutInDeckAction(self, ctx):
        jugador = _txt(ctx.player())
        cant = int(ctx.count.text) if getattr(ctx, "count", None) else 1
        carta = _txt(ctx.card()) if ctx.card() else None
        self._eventos_actuales.append(
            EventoNarrativo("put_deck", jugador, {"count": cant, "carta": carta})
        )
        return self.visitChildren(ctx)

    def visitShuffleAction(self, ctx):
        jugador = _txt(ctx.player())
        if ctx.INTO():
            cant = int(ctx.count.text) if getattr(ctx, "count", None) else 1
            carta = _txt(ctx.card()) if ctx.card() else None
            self._eventos_actuales.append(
                EventoNarrativo("shuffle_in", jugador, {"count": cant, "carta": carta})
            )
        return self.visitChildren(ctx)

    def visitDiscardAction(self, ctx):
        jugador = _txt(ctx.player())
        p = self.state.get_or_create_player(jugador)
        if ctx.card():
            carta = _txt(ctx.card())
            p.remove_card_from_hand(carta)
            self._eventos_actuales.append(EventoNarrativo("discard", jugador, {"carta": carta, "count": 1}))
        else:
            cant = int(ctx.count.text)
            self._eventos_actuales.append(EventoNarrativo("discard", jugador, {"carta": None, "count": cant}))
        return self.visitChildren(ctx)

    def visitDiscardFromPokemonEvent(self, ctx):
        jugador = _txt(ctx.pokemonRef().player())
        pkmn = _txt(ctx.pokemonRef().pokemon())
        cant = int(ctx.count.text) if getattr(ctx, "count", None) else 1
        carta = _txt(ctx.card()) if ctx.card() else None
        self._eventos_actuales.append(
            EventoNarrativo("discard_pkmn", jugador, {"pokemon": pkmn, "count": cant, "carta": carta})
        )
        return self.visitChildren(ctx)

    def visitWinnerDeclaration(self, ctx):
        ganador = _txt(ctx.winner)
        self.state.winner = ganador
        self.state.conceded = False
        motivo = "no_bench" if ctx.NO() else "prizes"
        self._cierre_evento = EventoNarrativo("win", ganador, {"motivo": motivo})
        return self.visitChildren(ctx)

    def visitConcedeDeclaration(self, ctx):
        ganador = _txt(ctx.winner)
        self.state.winner = ganador
        self.state.conceded = True
        self._cierre_evento = EventoNarrativo("concede", ganador)
        return self.visitChildren(ctx)

    # ---------------- agrupación y generación de texto ----------------

    def _agrupar_eventos(self, eventos: List[EventoNarrativo]) -> List[EventoNarrativo]:
        """Agrupa acciones consecutivas homogéneas (banca, descartes, premios añadidos a la mano)."""
        agrupados: List[EventoNarrativo] = []
        i = 0
        while i < len(eventos):
            ev = eventos[i]
            if ev.tipo == "bench":
                lista_pkmn = [ev.datos["pokemon"]]
                j = i + 1
                while j < len(eventos) and eventos[j].tipo == "bench" and eventos[j].jugador == ev.jugador:
                    lista_pkmn.append(eventos[j].datos["pokemon"])
                    j += 1
                agrupados.append(EventoNarrativo("bench_group", ev.jugador, {"pokemons": lista_pkmn}))
                i = j
            elif ev.tipo == "discard" and ev.datos.get("carta"):
                lista_cartas = [ev.datos["carta"]]
                j = i + 1
                while (j < len(eventos) and eventos[j].tipo == "discard"
                       and eventos[j].jugador == ev.jugador and eventos[j].datos.get("carta")):
                    lista_cartas.append(eventos[j].datos["carta"])
                    j += 1
                agrupados.append(EventoNarrativo("discard_group", ev.jugador, {"cartas": lista_cartas}))
                i = j
            elif ev.tipo == "hand_add" and ev.datos.get("carta"):
                lista_cartas = [ev.datos["carta"]]
                j = i + 1
                while (j < len(eventos) and eventos[j].tipo == "hand_add"
                       and eventos[j].jugador == ev.jugador and eventos[j].datos.get("carta")):
                    lista_cartas.append(eventos[j].datos["carta"])
                    j += 1
                agrupados.append(EventoNarrativo("hand_add_group", ev.jugador, {"cartas": lista_cartas}))
                i = j
            else:
                agrupados.append(ev)
                i += 1
        return agrupados

    def _redactar_introduccion(self) -> str:
        jugadores = list(self.state.players.keys())
        if len(jugadores) < 2:
            return "Comenzó el encuentro de Pokémon TCG Live con los preparativos iniciales."

        j1, j2 = jugadores[0], jugadores[1]
        frases = []

        if self._ganador_moneda and self._quien_empieza:
            plantilla = self._elegir("intro", [
                f"El encuentro entre {j1} y {j2} arrancó tras el lanzamiento de moneda favorable a {self._ganador_moneda}, decidiéndose que {self._quien_empieza} abriera las hostilidades.",
                f"Tras resolverse el sorteo inicial en favor de {self._ganador_moneda}, quedó establecido que {self._quien_empieza} tomaría la iniciativa en el duelo frente a {j1 if self._quien_empieza == j2 else j2}."
            ])
            frases.append(plantilla)
        else:
            frases.append(f"{j1} y {j2} saltaron al tablero para disputar una nueva partida.")

        for j, cant in self._mulligans.items():
            veces = "un mulligan" if cant == 1 else f"{cant} mulligans"
            frases.append(f"{j} tuvo que realizar {veces} antes de conseguir un Pokémon Básico en su mano inicial.")

        despliegues = []
        for j in (j1, j2):
            activo = self._activos_iniciales.get(j)
            banca = self._banca_inicial.get(j, [])
            if activo and banca:
                despliegues.append(f"{j} situó a {activo} en el puesto activo respaldado por {_enumerar(banca)} en la banca")
            elif activo:
                despliegues.append(f"{j} apostó por {activo} como Pokémon activo de salida")
        if despliegues:
            frases.append("En la preparación del tablero, " + " y ".join(despliegues) + ".")

        return " ".join(frases)

    def _redactar_evento(self, ev: EventoNarrativo, jugador_turno: str, es_primero: bool) -> Optional[str]:
        t = ev.tipo
        d = ev.datos
        sujeto = ev.jugador if ev.jugador != jugador_turno else self._elegir("sujeto", [
            ev.jugador, "el jugador", "este"
        ])
        if es_primero:
            sujeto = ev.jugador

        if t == "bench_group":
            pkmns = _enumerar(d["pokemons"])
            return self._elegir("bench", [
                f"{sujeto} bajó a {pkmns} a la banca",
                f"{sujeto} reforzó su banca con {pkmns}",
                f"{sujeto} desplegó a {pkmns} en la zona de reserva"
            ])

        if t == "play_active":
            return f"{sujeto} colocó a {d['pokemon']} directamente en el puesto activo"

        if t == "draw_named":
            return self._elegir("draw_named", [
                f"{sujeto} incorporó {d['carta']} a su mano",
                f"{sujeto} robó {d['carta']}"
            ])

        if t == "draw_count":
            cant_str = _num_cartas(d["count"])
            if d.get("mulligan"):
                return f"{sujeto} robó {cant_str} adicionales por el mulligan rival"
            return self._elegir("draw_count", [
                f"{sujeto} robó {cant_str} del mazo",
                f"{sujeto} añadió {cant_str} a su mano"
            ])

        if t == "draw_bench_count":
            return f"{sujeto} robó {_num_cartas(d['count'])} y las bajó directamente a la banca"

        if t == "hand_add_group":
            return f"sumó {_enumerar(d['cartas'])} a su mano"

        if t == "hand_add":
            if d["carta"]:
                return f"sumó {d['carta']} a su mano"
            return "añadió una carta a su mano"

        if t == "trainer":
            return self._elegir("trainer", [
                f"{sujeto} jugó {d['carta']}",
                f"{sujeto} activó la carta {d['carta']}",
                f"{sujeto} recurrió a {d['carta']}"
            ])

        if t == "stadium":
            return f"{sujeto} puso en juego el estadio {d['carta']}"

        if t == "activated":
            return f"se activó el efecto de {d['carta']}"

        if t == "energy":
            lugar = "en el puesto activo" if d["activo"] else "en la banca"
            return self._elegir("energy", [
                f"{sujeto} unió una {d['energia']} a {d['objetivo']} {lugar}",
                f"{sujeto} cargó a {d['objetivo']} con {d['energia']}"
            ])

        if t == "evolve":
            return self._elegir("evolve", [
                f"{sujeto} evolucionó a {d['base']} en {d['evo']}",
                f"{d['base']} completó su evolución a {d['evo']}"
            ])

        if t == "devolve":
            return f"{sujeto} desevolucionó a {d['evo']} de vuelta a {d['base']}"

        if t == "switch":
            return self._elegir("switch", [
                f"{sujeto} retiró a {d['anterior']} para adelantar a {d['nuevo']} al puesto activo",
                f"{d['nuevo']} intercambió su posición con {d['anterior']} para tomar el protagonismo en primera línea"
            ])

        if t == "promote":
            return self._elegir("promote", [
                f"{ev.jugador} adelantó a {d['pokemon']} al puesto activo",
                f"{d['pokemon']} pasó a ocupar el puesto activo de {ev.jugador}"
            ])

        if t == "retreat":
            return f"{sujeto} retiró a {d['pokemon']} hacia la banca"

        if t == "attack":
            danio = d["danio"]
            victima = f" sobre {d['victima']}" if d["victima"] else ""
            if danio == 0:
                base = self._elegir("ability", [
                    f"{d['atacante']} activó la habilidad {d['ataque']}{victima}",
                    f"{d['atacante']} recurrió a {d['ataque']}{victima}"
                ])
            elif danio >= 200:
                base = self._elegir("atk_heavy", [
                    f"{d['atacante']} desató un devastador {d['ataque']}{victima} que infligió {danio} puntos de daño",
                    f"con un golpe demoledor, {d['atacante']} conectó {d['ataque']}{victima} por {danio} de daño"
                ])
            elif danio <= 50:
                base = self._elegir("atk_light", [
                    f"{d['atacante']} tanteó al rival con {d['ataque']}{victima}, sumando {danio} puntos de daño",
                    f"{d['atacante']} utilizó {d['ataque']}{victima} para rascar {danio} de daño"
                ])
            else:
                base = self._elegir("atk_mid", [
                    f"{d['atacante']} golpeó{victima} con {d['ataque']} causando {danio} puntos de daño",
                    f"{d['atacante']} atacó con {d['ataque']}{victima} e infligió {danio} de daño"
                ])

            if d["desglose"]:
                partes = [f"{etq} ({pts})" for etq, pts in d["desglose"]]
                base += f" [desglose: {', '.join(partes)}]"
            return base

        if t == "damage_taken":
            return f"{d['pokemon']} de {ev.jugador} recibió {d['danio']} puntos de daño"

        if t == "counters":
            cant = "un contador" if d["contadores"] == 1 else f"{d['contadores']} contadores"
            return f"{sujeto} colocó {cant} de daño sobre {d['pokemon']} de {d['rival']}"

        if t == "prevented":
            return f"el daño dirigido a {d['pokemon']} quedó prevenido"

        if t == "coin_result":
            lado = "cara" if d["cara"] else "cruz"
            return f"{sujeto} lanzó una moneda que cayó en {lado}"

        if t == "ko":
            return self._elegir("ko", [
                f"{d['victima']} de {d['rival']} quedó fuera de combate",
                f"el golpe dejó fuera de combate a {d['victima']}"
            ])

        if t == "prize":
            premios_str = _num_premios(d["count"])
            rest = d["restantes"]
            if rest == 0:
                return f"{ev.jugador} cobró {premios_str}, agotando su pila de premios para sentenciar la partida"
            if rest == 1:
                return f"{ev.jugador} recogió {premios_str} y se quedó a un solo paso de la victoria"
            return self._elegir("prize", [
                f"{ev.jugador} reclamó {premios_str} (le restan {rest})",
                f"{ev.jugador} sumó {premios_str} a su marcador"
            ])

        if t == "to_hand":
            return f"{sujeto} devolvió a {d['pokemon']} a su mano"

        if t == "to_prizes":
            return f"{sujeto} movió {_num_cartas(d['count'])} a la zona de premios"

        if t == "put_deck":
            que = d["carta"] if d["carta"] else _num_cartas(d["count"])
            return f"{sujeto} devolvió {que} a su mazo"

        if t == "shuffle_in":
            que = d["carta"] if d["carta"] else _num_cartas(d["count"])
            return f"{sujeto} barajó {que} de vuelta en su mazo"

        if t == "discard_group":
            return f"{sujeto} descartó {_enumerar(d['cartas'])}"

        if t == "discard":
            return f"{sujeto} descartó {_num_cartas(d['count'])}"

        if t == "discard_pkmn":
            if d["carta"]:
                return f"se descartó {d['carta']} de {d['pokemon']}"
            verbo = "se descartó" if d["count"] == 1 else "se descartaron"
            return f"{verbo} {_num_cartas(d['count'])} de {d['pokemon']}"

        if t == "timeout":
            return f"{ev.jugador} agotó el tiempo sin realizar acciones"

        return None

    def _redactar_turno(self, jugador: str, num_turno_jugador: int, eventos: List[EventoNarrativo]) -> str:
        agrupados = self._agrupar_eventos(eventos)
        ord_masc = self._ordinal_masculino(num_turno_jugador)
        ord_fem = self._ordinal_femenino(num_turno_jugador)

        apertura = self._elegir("apertura_turno", [
            f"En su {ord_masc} turno, ",
            f"Llegado el {ord_masc} turno de {jugador}, ",
            f"Durante su {ord_fem} intervención, "
        ])

        if not agrupados:
            return f"{apertura}{jugador} cerró su turno sin movimientos destacables."

        frases_brutas: List[str] = []
        for idx, ev in enumerate(agrupados):
            texto_ev = self._redactar_evento(ev, jugador, es_primero=(idx == 0))
            if texto_ev:
                frases_brutas.append(texto_ev)

        if not frases_brutas:
            return f"{apertura}{jugador} completó su turno sin incidencias relevantes."

        conectores = [
            ". A continuación, ",
            ". Después, ",
            "; acto seguido, ",
            ". Posteriormente, ",
            "; además, "
        ]
        resultado = apertura + frases_brutas[0]
        for frase in frases_brutas[1:]:
            con = self._elegir("conector", conectores)
            resultado += con + frase
        if not resultado.endswith("."):
            resultado += "."
        return resultado

    def _redactar_cierre(self) -> str:
        ganador = self.state.winner
        if not ganador:
            return "El encuentro concluyó sin un vencedor oficial registrado en la traza."

        perdedor = next((j for j in self.state.players if j != ganador), "su rival")
        p_gan = self.state.players.get(ganador)
        p_per = self.state.players.get(perdedor)

        if self._cierre_evento and self._cierre_evento.tipo == "concede":
            motivo = f"Tras {self.state.turn_count} turnos disputados, {perdedor} optó por conceder la partida, otorgando la victoria definitiva a {ganador}."
        elif self._cierre_evento and self._cierre_evento.datos.get("motivo") == "no_bench":
            motivo = f"Después de {self.state.turn_count} turnos, {ganador} se alzó con el triunfo al dejar a {perdedor} sin Pokémon disponibles en la banca."
        else:
            motivo = f"Con todos sus premios reclamados tras {self.state.turn_count} turnos de duelo, {ganador} selló su victoria frente a {perdedor}."

        if p_gan and p_per:
            balance = (
                f" En el balance estadístico final, {ganador} sumó {p_gan.kos_scored} K.O. y {p_gan.total_damage_dealt} puntos de daño total, "
                f"mientras que {perdedor} registró {p_per.kos_scored} K.O. y {p_per.total_damage_dealt} puntos de daño."
            )
            return motivo + balance
        return motivo

    def construir_cronica(self) -> str:
        parrafos = [self._redactar_introduccion()]
        for jugador, num_turno_j, eventos in self._turnos:
            parrafos.append(self._redactar_turno(jugador, num_turno_j, eventos))
        parrafos.append(self._redactar_cierre())
        return "\n\n".join(parrafos)