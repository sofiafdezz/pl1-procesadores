# Práctica 1 — Procesadores de Lenguaje (PL1)
**Universidad de Alcalá · 2026**

Proyecto de implementación de analizadores léxicos, sintácticos y AST para **C-** y **Pokémon TCG Live** utilizando **ANTLR4** con backend en **Python 3**.

---

## 🛠️ Requisitos e Instalación

### 1. Requisitos previos
- **Java** (JRE/JDK 11+): Necesario para ejecutar el generador de ANTLR4 (`java -version`).
- **Python 3.10+**: Entorno de ejecución (`python3 --version`).

### 2. Configuración del entorno
```bash
# 1. Crear entorno virtual
python3 -m venv .venv

# 2. Activar entorno virtual
source .venv/bin/activate   # En Linux / Mac
# .venv\Scripts\activate   # En Windows

# 3. Instalar dependencias
pip install -r requirements.txt
```

### 3. Compilar las gramáticas
Cada vez que se modifique o añada un fichero `.g4`:
```bash
./build_grammars.sh
```

---

## 📁 Estructura del Proyecto

```text
├── cminus/
│   ├── grammar/           <- Gramáticas .g4 de C- (básico y extensiones)
│   └── src/               <- Código Python generado por ANTLR y drivers
├── pokemon/
│   ├── grammar/           <- Gramática .g4 para los logs de Pokémon
│   └── src/               <- Analizadores y Listeners/Visitors del juego
├── memoria/               <- Documentación e informe final
├── pruebas/               <- Casos de prueba C-
├── PruebasPokemonTCGLive/  <- Logs de partidas Pokémon
├── build_grammars.sh      <- Script para compilar todas las gramáticas
└── requirements.txt       <- Runtime de ANTLR4 para Python
```

---

## 💻 Extensiones Recomendadas para VS Code

Al abrir este proyecto en VS Code se sugerirá instalar:
1. **ANTLR4 grammar syntax support** (`mike-lischke.vscode-antlr4`) — Resaltado de sintaxis, depuración y visualización gráfica del árbol sintáctico.
2. **Python** (`ms-python.python`) — Soporte y depuración para Python.
