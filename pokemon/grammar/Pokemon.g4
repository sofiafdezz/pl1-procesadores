grammar Pokemon;

// =====================================================================
//  Apartado 2 - Gramática de logs de Pokémon TCG Live (nivel básico)
//  Parser: reglas en minúscula. Lexer: tokens en mayúscula.
//
//  Los nombres (cartas, Pokémon, ataques, jugadores) se reconocen por su
//  patrón, sin lista cerrada. Los de cartas y ataques se validan después
//  contra el índice de nombres reservados (pokemon/src/nombres.py).
// =====================================================================

// ---------------------------------------------------------------------
//  Parser
// ---------------------------------------------------------------------

game
    : NL* setupBlock turn* gameEnd NL* EOF
    ;

// Bloque inicial: moneda, mano inicial, mulligans y colocación inicial
setupBlock
    : SETUP NL (logLine NL)+
    ;

// Cabecera "X's Turn" seguida de sus acciones
turn
    : player POSS TURN NL (logLine NL)*                                   # TurnBlock
    ;

// Una línea principal y, opcionalmente, sus sub-líneas (- ...) y listas (• ...)
logLine
    : turnAction (NL subLine)*
    ;

subLine
    : DASH turnAction                                                     # SubAction
    | DASH NUMBER DRAWN CARDS DOT                                         # DrawnSummary
    | DASH CARDS REVEALED FROM MULLIGAN NUMBER                            # MulliganReveal
    | DASH DAMAGE BREAKDOWN COLON                                         # DamageBreakdownHeader
    | BULLET cardList                                                     # CardListItem
    | BULLET breakdownLine                                                # BreakdownItem
    ;

// Acciones de turno, divididas en subreglas por categoría para facilitar la lectura
// y depuración. Las etiquetas de elemento (energy=, attacker=...) y de alternativa
// (# DrawAction, # AttackAction...) son las acordadas con el Visitor.
turnAction
    : cardDrawAction
    | cardPlayAction
    | energyEvolveAction
    | activeChangeAction
    | combatAction
    | handDeckAction
    | turnSetupAction
    ;

// Robo
cardDrawAction
    : player DREW (A CARD | card) DOT                                     # DrawAction
    | player DREW count=NUMBER CARDS (FOR THE OPENING HAND)? DOT          # DrawAction
    | player DREW (count=NUMBER CARDS AND PLAYED THEM | card AND PLAYED IT) TO THE BENCH DOT # DrawToBenchAction
    | drawer=player DREW count=NUMBER MORE_ (CARD | CARDS) BECAUSE mulliganPlayer=player TOOK AT LEAST mulligans=NUMBER (MULLIGAN | MULLIGANS) DOT # DrawAction
    ;

// Jugar cartas
cardPlayAction
    : player PLAYED card TO THE ACTIVE SPOT DOT                           # PlayActiveAction
    | player PLAYED card TO THE BENCH DOT                                 # PlayBenchAction
    | player PLAYED card TO THE STADIUM SPOT DOT                          # PlayStadiumAction
    | player PLAYED card DOT                                              # PlayTrainerAction
    | card WAS ACTIVATED DOT                                              # CardActivatedEvent
    ;

// Energía y evolución
energyEvolveAction
    : player ATTACHED energy=card TO target=pokemon (ON THE BENCH | IN THE ACTIVE SPOT) DOT # AttachEnergyAction
    | player EVOLVED base=pokemon TO evolved=pokemon (ON THE BENCH | IN THE ACTIVE SPOT) DOT # EvolveAction
    | player DEVOLVED evolved=pokemonRef TO base=pokemon (ON THE BENCH | IN THE ACTIVE SPOT) DOT # DevolveAction
    ;

// Cambios de Pokémon activo
activeChangeAction
    : newActive=pokemonRef WAS SWITCHED WITH previous=pokemonRef TO BECOME THE ACTIVE POKEMON DOT # SwitchAction
    | pokemonRef IS NOW IN THE ACTIVE SPOT DOT                            # ActiveSpotEvent
    | player RETREATED pokemon TO THE BENCH DOT                           # RetreatAction
    ;

// Combate
combatAction
    : attacker=pokemonRef USED attack=move (ON victim=pokemonRef FOR damage=NUMBER DAMAGE)? DOT # AttackAction
    | player CHOSE attack=move DOT?                                       # ChooseAttackAction
    | pokemonRef TOOK damage=NUMBER DAMAGE DOT                            # DamageTakenAction
    | player PUT counters=NUMBER DAMAGE COUNTERS ON pokemonRef DOT        # DamageCountersAction
    | DAMAGE TO pokemon WAS PREVENTED DOT                                 # DamagePreventedEvent
    | player FLIPPED (A COIN | NUMBER COINS) COMMA? AND (IT | NUMBER) LANDED ON (HEADS | TAILS) DOT # CoinFlipResult
    | victim=pokemonRef WAS KNOCKED OUT BANG                              # KoEvent
    | player TOOK (A | count=NUMBER) PRIZE (CARD | CARDS) DOT             # PrizeEvent
    ;

// Mano, mazo, descarte y premios
handDeckAction
    : (A CARD | card) WAS ADDED TO player POSS HAND DOT                   # HandAddAction
    | player MOVED pokemonRef TO THEIR HAND DOT                           # MoveToHandAction
    | player MOVED owner=player POSS count=NUMBER CARDS TO THE PRIZE CARDS DOT # MoveToPrizesAction
    | player PUT (A CARD | count=NUMBER CARDS | card) ON THE? (TOP | BOTTOM) OF THEIR DECK DOT # PutInDeckAction
    | player SHUFFLED (THEIR (DECK | CARDS | PRIZE CARDS) | (count=NUMBER CARDS | card) INTO THEIR DECK) DOT # ShuffleAction
    | player DISCARDED (count=NUMBER CARDS | card) DOT                    # DiscardAction
    | (count=NUMBER CARDS | card) (WAS | WERE) DISCARDED FROM pokemonRef DOT # DiscardFromPokemonEvent
    ;

// Turno y preparación
turnSetupAction
    : player ENDED THEIR TURN DOT                                         # EndTurnAction
    | player DIDNT TAKE AN ACTION IN TIME DOT                             # TimeoutEvent
    | player CHOSE (HEADS | TAILS) FOR THE OPENING COIN FLIP DOT          # CoinFlipAction
    | player WON THE COIN TOSS DOT                                        # CoinTossAction
    | player DECIDED TO GO (FIRST | SECOND) DOT                           # DecideFirstAction
    | player TOOK (A MULLIGAN | NUMBER MULLIGANS) DOT                     # MulliganAction
    ;

// Fin de partida: victoria por las reglas del juego o por rendición
gameEnd
    : ALL PRIZE CARDS TAKEN DOT winner=player WINS DOT                    # WinnerDeclaration
    | (OPPONENT | player) TOOK ALL OF THEIR PRIZE CARDS DOT winner=player WINS DOT # WinnerDeclaration
    | KNOCKED OUT WITH NO BENCHED POKEMON DOT winner=player WINS DOT       # WinnerDeclaration
    | (OPPONENT | player) CONCEDED DOT winner=player WINS DOT             # ConcedeDeclaration
    ;

// Referencias
player
    : nameWord+
    ;

pokemonRef
    : player POSS pokemon
    ;

// Tres papeles distintos para un mismo patrón de nombre. La gramática no cierra
// la lista de nombres: se comprueban contra el índice de nombres reservados
// (construido en ejecución a partir de logs/) después del análisis sintáctico.
card
    : name
    ;

pokemon
    : name
    ;

move
    : name
    ;

// Secuencia de palabras: "Mega Lucario ex", "Lillie's Determination", "Law of the Underworld"
name
    : nameWord+ (POSS nameWord+)*
    ;

// Palabras clave que también aparecen dentro de nombres de cartas o ataques
nameWord
    : WORD
    | THE           // "Flip the Script", "Law of the Underworld"
    | OF            // "Forest of Vitality"
    | AT            // "Academy at Night"
    | FLIP          // "Flip the Script"
    | POKEMON       // cartas tipo "Pokémon Catcher"
    ;

cardList
    : card (COMMA card)*
    ;

// "Base damage: 130 damage", "(Item) Premium Power Pro: 30 damage", "4 attached Energy: 120 damage"
breakdownLine
    : breakdownLabel COLON NUMBER DAMAGE
    ;

// Texto libre hasta los dos puntos: cada carta o efecto describe su modificador a su manera
breakdownLabel
    : ~(COLON | NL)+
    ;

// ---------------------------------------------------------------------
//  Lexer
// ---------------------------------------------------------------------

// Palabras de estructura (van ANTES de WORD: en empate de longitud gana la primera)
SETUP       : 'Setup' ;
TURN        : [Tt]'urn' ;
DREW        : 'drew' ;
PLAYED      : 'played' ;
ATTACHED    : 'attached' ;
EVOLVED     : 'evolved' ;
DEVOLVED    : 'devolved' ;
USED        : 'used' ;
SHUFFLED    : 'shuffled' ;
DISCARDED   : 'discarded' ;
RETREATED   : 'retreated' ;
TOOK        : 'took' ;
PUT         : 'put' ;
ENDED       : 'ended' ;
CONCEDED    : 'conceded' ;
WINS        : 'wins' ;
WON         : 'won' ;
CHOSE       : 'chose' ;
DECIDED     : 'decided' ;
FLIPPED     : 'flipped' ;
LANDED      : 'landed' ;
ACTIVATED   : 'activated' ;
PREVENTED   : 'prevented' ;
REVEALED    : 'revealed' ;
DIDNT       : 'didn' ['’] 't' ;
TAKE        : 'take' ;
GO          : 'go' ;
FIRST       : 'first' ;
SECOND      : 'second' ;
HEADS       : 'heads' ;
TAILS       : 'tails' ;
COIN        : 'coin' ;
COINS       : 'coins' ;
TOSS        : 'toss' ;
OPENING     : 'opening' ;
HAND        : 'hand' ;
WAS         : 'was' ;
WERE        : 'were' ;
IS          : 'is' ;
IT          : 'it' ;
NOW         : 'now' ;
IN          : 'in' ;
ON          : 'on' ;
OF          : 'of' ;
AT          : 'at' ;
AN          : 'an' ;
NO          : 'no' ;
TO          : 'to' ;
FOR         : 'for' ;
WITH        : 'with' ;
BECOME      : 'become' ;
BECAUSE     : 'because' ;
LEAST       : 'least' ;
MORE_       : 'more' ;      // MORE es palabra reservada de ANTLR
SWITCHED    : 'switched' ;
ADDED       : 'added' ;
MOVED       : 'moved' ;
FROM        : 'from' ;
INTO        : 'into' ;
AND         : 'and' ;
THEM        : 'them' ;
THEIR       : 'their' ;
DECK        : 'deck' ;
TOP         : 'top' ;
BOTTOM      : 'bottom' ;
ACTION      : 'action' ;
TIME        : 'time' ;
COUNTERS    : 'counters' ;
CARD        : 'card' ;
CARDS       : [Cc]'ards' ;
DRAWN       : 'drawn' ;
MULLIGAN    : [Mm]'ulligan' ;
MULLIGANS   : [Mm]'ulligans' ;
PRIZE       : 'Prize' ;
TAKEN       : 'taken' ;
ALL         : [Aa]'ll' ;
OPPONENT    : 'Opponent' ;
ACTIVE      : 'Active' ;
SPOT        : [Ss]'pot' ;
BENCH       : 'Bench' ;
BENCHED     : 'Benched' ;
STADIUM     : 'Stadium' ;
POKEMON     : 'Pokémon' ;
KNOCKED     : 'Knocked' ;
OUT         : 'Out' ;
BREAKDOWN   : 'breakdown' ;
DAMAGE      : [Dd]'amage' ;
THE         : [Tt]'he' ;
FLIP        : 'flip' ;
A           : [Aa] ;
NUMBER      : [0-9]+ ;

// Signos
POSS        : ('\'' | '’') 's' ;   // posesivo: DrCompiler's / DrCompiler’s (apóstrofo recto o curvo)
DOT         : '.' ;
COMMA       : ',' ;
COLON       : ':' ;
BANG        : '!' ;
DASH        : '-' ;
BULLET      : '•' ;
LPAREN      : '(' ;
RPAREN      : ')' ;

// Palabras genéricas: nombres de jugadores, cartas, Pokémon y ataques.
// Admiten '_' y dígitos (Mar_GP, sherriff2017); si empiezan por dígito necesitan
// al menos una letra, para no confundirse con NUMBER ("38abc" es WORD, "38" es NUMBER).
WORD        : [A-Za-zÀ-ÿ_] [A-Za-z0-9À-ÿ_\-]*
            | [0-9]+ [A-Za-zÀ-ÿ_] [A-Za-z0-9À-ÿ_\-]*
            ;

NL          : ('\r'? '\n')+ ;
WS          : [ \t ﻿]+ -> skip ;   // incluye espacio duro y BOM de editores de texto
