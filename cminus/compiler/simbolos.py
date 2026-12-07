"""
Tabla de símbolos con ámbitos (global, de función y de bloque).

Es el contrato entre el análisis semántico y la generación de código: lo que el generador
necesita saber de un nombre (dónde está y cuánto ocupa) está en su Simbolo.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

PALABRA = 4  # bytes: int, char, bool y direcciones ocupan una palabra de RV32


class Tipo(Enum):
    INT = "int"
    CHAR = "char"
    BOOL = "bool"
    VOID = "void"
    ERROR = "error"  # ya se ha informado del problema: no generar más errores a partir de él


class Categoria(Enum):
    VARIABLE = "variable"
    ARRAY = "array"
    PARAMETRO = "parámetro"
    PARAMETRO_ARRAY = "parámetro array"
    FUNCION = "función"


@dataclass(eq=False)
class Simbolo:
    nombre: str
    categoria: Categoria
    tipo: Tipo                       # tipo del dato; en funciones, tipo de retorno
    linea: int = 0
    es_global: bool = False
    num_elementos: int = 1           # > 1 solo en arrays declarados
    etiqueta: Optional[str] = None   # globales y funciones: etiqueta en ensamblador
    offset: Optional[int] = None     # locales y parámetros: desplazamiento respecto a s0
    parametros: list = field(default_factory=list)  # solo funciones
    tam_marco: int = 0               # solo funciones: bytes del registro de activación
    predefinida: bool = False        # input y output

    @property
    def es_funcion(self) -> bool:
        return self.categoria is Categoria.FUNCION

    @property
    def es_array(self) -> bool:
        return self.categoria in (Categoria.ARRAY, Categoria.PARAMETRO_ARRAY)

    @property
    def tamano(self) -> int:
        """Bytes que ocupa. Un parámetro array solo guarda la dirección base."""
        if self.es_funcion:
            return 0
        return PALABRA * self.num_elementos


class Ambito:
    def __init__(self, nombre: str, padre: Optional["Ambito"] = None):
        self.nombre = nombre
        self.padre = padre
        self.simbolos: dict[str, Simbolo] = {}
        self.hijos: list[Ambito] = []


class TablaSimbolos:
    """
    Árbol de ámbitos. 'actual' recorre la rama que se está analizando; los ámbitos cerrados
    no se borran, para poder mostrarlos (opción --tabla del compilador).
    """

    def __init__(self):
        self.raiz = Ambito("global")
        self.actual = self.raiz
        self._predefinir()

    def _predefinir(self):
        x = Simbolo("x", Categoria.PARAMETRO, Tipo.INT)
        self.declarar(Simbolo("input", Categoria.FUNCION, Tipo.INT,
                              es_global=True, etiqueta="f_input", predefinida=True))
        self.declarar(Simbolo("output", Categoria.FUNCION, Tipo.VOID, es_global=True,
                              etiqueta="f_output", parametros=[x], predefinida=True))

    def abrir(self, nombre: str) -> None:
        hijo = Ambito(nombre, self.actual)
        self.actual.hijos.append(hijo)
        self.actual = hijo

    def cerrar(self) -> None:
        self.actual = self.actual.padre

    @property
    def en_global(self) -> bool:
        return self.actual is self.raiz

    def declarar(self, simbolo: Simbolo) -> Optional[Simbolo]:
        """Declara en el ámbito actual. Si el nombre ya existe en él, devuelve el anterior."""
        anterior = self.actual.simbolos.get(simbolo.nombre)
        if anterior is None:
            self.actual.simbolos[simbolo.nombre] = simbolo
        return anterior

    def buscar(self, nombre: str) -> Optional[Simbolo]:
        """Busca desde el ámbito actual hacia fuera: gana la declaración más interna."""
        ambito = self.actual
        while ambito is not None:
            if nombre in ambito.simbolos:
                return ambito.simbolos[nombre]
            ambito = ambito.padre
        return None

    def volcado(self) -> str:
        lineas: list[str] = []

        def recorre(ambito: Ambito, nivel: int):
            margen = "  " * nivel
            lineas.append(f"{margen}ámbito {ambito.nombre}")
            for s in ambito.simbolos.values():
                if s.predefinida:
                    lugar = "predefinida"
                elif s.es_funcion:
                    lugar = f"etiqueta {s.etiqueta}, marco {s.tam_marco} bytes"
                elif s.es_global:
                    lugar = f"etiqueta {s.etiqueta}, {s.tamano} bytes"
                else:
                    lugar = f"{s.offset}(s0), {s.tamano} bytes"
                lineas.append(f"{margen}  {s.nombre:<12} {s.categoria.value:<16} "
                              f"{s.tipo.value:<5} {lugar}")
            for hijo in ambito.hijos:
                recorre(hijo, nivel + 1)

        recorre(self.raiz, 0)
        return "\n".join(lineas)
