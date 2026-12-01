# Registro de Mejoras de PL1 hacia PL2

Este documento resume las refactorizaciones y mejoras aplicadas sobre el código base de **PL1** para facilitar el desarrollo y la depuración de **PL2** (análisis semántico, tabla de símbolos y generación/recorrido de AST).

---

## 1. Gramática de Pokémon TCG Live (`pokemon/grammar/Pokemon.g4`)

1. **Modularización de `turnAction`**:
   La regla monolítica `turnAction` (33 alternativas) se dividió en 7 subreglas temáticas respetando las secciones originales:
   - `cardDrawAction` (robo de cartas)
   - `cardPlayAction` (jugar cartas)
   - `energyEvolveAction` (energía y evolución)
   - `activeChangeAction` (cambios de Pokémon activo y retirada)
   - `combatAction` (combate, daño, K.O. y premios)
   - `handDeckAction` (mano, mazo, descarte y premios)
   - `turnSetupAction` (fin de turno, tiempo, moneda y mulligans)
   - `turnAction` delega directamente en estas 7 subreglas, manteniendo compatibilidad con `logLine`, `subLine` y `pokemon/src/inventario_lineas.py`.

2. **Desambiguación de etiquetas `#` y elementos**:
   - Se separó `# DrawToBenchAction` de `# DrawAction` para distinguir el robo normal del robo jugado directamente a la banca (`drew ... and played it/them to the Bench`).
   - Se separó `# DiscardFromPokemonEvent` de `# DiscardAction` para distinguir el descarte desde la mano del descarte desde un Pokémon.
   - Se añadieron etiquetas nominales a elementos repetidos o numéricos sin nombre:
     - `drawer=player`, `mulliganPlayer=player`, `mulligans=NUMBER` en el robo por mulligan.
     - `owner=player`, `count=NUMBER` en `MoveToPrizesAction`, `PutInDeckAction`, `ShuffleAction`, `DiscardAction`, `DiscardFromPokemonEvent` y `DrawAction`.
     - `damage=NUMBER` en `DamageTakenAction` y `counters=NUMBER` en `DamageCountersAction`.

---

## 2. Visitor y Estado de Partida de Pokémon (`pokemon/src/`)

1. **`pokemon/src/game_state.py`**:
   - Añadidos `PlayerState.devolve_pokemon(evolved_name, base_name)` y `PlayerState.move_pokemon_to_hand(pokemon_name)`.

2. **`pokemon/src/visitor.py`**:
   - Actualizado `visitDrawAction` para usar `ctx.drawer` cuando está presente, evitando ambigüedad posicional.
   - Añadidos los métodos faltantes respecto a la gramática:
     - `visitDrawToBenchAction`
     - `visitPlayStadiumAction`
     - `visitDevolveAction`
     - `visitMoveToHandAction`
     - `visitDiscardAction`

3. **`pokemon/src/test_visitor.py`**:
   - Añadida prueba de integración `test_visitor_real_log()`, que analiza `logs/DrCompiler_Log_1.txt` con `PokemonLexer`, `PokemonParser` y `PokemonGameStateVisitor` para detectar regresiones entre la gramática y el Visitor.

4. **`pokemon/generar_parser.py`**:
   - Añadida la función `_resolver_java()` con fallback automático a `/opt/homebrew/opt/openjdk/bin/java` en macOS si `JAVA_HOME` no está definido.

---

## 3. Gramática y Pruebas de C- (`cminus/`)

1. **`cminus/CMinus.g4`**:
   - Añadidas etiquetas `#` en todas las alternativas de `declaration`, `varDeclaration`, `typeSpecifier`, `params`, `param`, `statement`, `iterationStmt`, `expression`, `logicOrExpression`, `logicAndExpression`, `var`, `additiveExpression`, `term`, `unaryExpression` y `factor`.
   - Añadidas etiquetas de elemento (`size=`, `cond=`, `thenBranch=`, `elseBranch=`, `init=`, `step=`, `body=`, `value=`, `left=`, `right=`, `op=`, `index=`, `operand=`) para simplificar la implementación del Visitor semántico en PL2.
   - Se mantiene `cminus/CMinus.g4` en su ubicación original para no romper `.vscode/launch.json` ni las referencias de la memoria de PL1.

2. **`cminus/comprobar_pruebas.py`**:
   - Eliminado el `CustomErrorListener` duplicado para reutilizar el gestor común `error.py` (`analizar`).
   - Ampliado para ejecutar tanto las pruebas básicas (`cminus/pruebas/`) como las de extensión (`cminus/pruebas_ext/`), diferenciando pruebas válidas de pruebas con errores esperados.

---

## 4. Script de Compilación (`build_grammars.sh`)

- Añadida detección automática de `/opt/homebrew/opt/openjdk/bin/java` cuando `JAVA_HOME` no está exportado y uso preferente de `.venv/bin/python3` si existe.

---

## 5. Verificación tras los cambios

- `./build_grammars.sh`: compilación limpia de `cminus/CMinus.g4` y `pokemon/grammar/Pokemon.g4`.
- `.venv/bin/python3 cminus/comprobar_pruebas.py`: básicas válidas `7/7`, básicas error `3/3`, ext. válidas `6/6`, ext. error `4/4`.
- `.venv/bin/python3 pokemon/src/comprobar_logs.py`: `7/7` logs aceptados, `0` rechazados, índice con `145` nombres.
- `.venv/bin/python3 pokemon/src/inventario_lineas.py`: `1176` líneas analizadas, `0` no reconocidas.
- `.venv/bin/python3 pokemon/src/test_visitor.py`: pruebas unitarias de `GameState` y prueba de integración sobre `DrCompiler_Log_1.txt` superadas.
- `.venv/bin/python3 pokemon/src/analizar_log.py logs/DrCompiler_Log_1.txt`: análisis y resumen de partida generados sin errores.

