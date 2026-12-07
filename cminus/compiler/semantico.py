"""
Análisis semántico de C− (y sus ampliaciones): un único recorrido del árbol con un Visitor.

Basta una pasada porque C− obliga a declarar antes de usar. El recorrido construye la tabla de
símbolos, calcula el tipo de cada expresión, acumula todos los errores y anota el árbol para
que el generador de código no tenga que volver a resolver nombres.
"""

from dataclasses import dataclass, field

from CMinusParser import CMinusParser
from CMinusVisitor import CMinusVisitor

from compiler.simbolos import PALABRA, Categoria, Simbolo, TablaSimbolos, Tipo

MAX_INT = 2**31 - 1
ARGS_EN_REGISTROS = 8  # a0-a7
NUMERICOS = (Tipo.INT, Tipo.BOOL)  # bool se convierte a int (0/1); al revés no


@dataclass
class ErrorSemantico:
    linea: int
    mensaje: str

    def __str__(self) -> str:
        return f"Error semántico (línea {self.linea}): {self.mensaje}"


@dataclass
class InfoSemantica:
    """Resultado del análisis. Las claves de los diccionarios son nodos del árbol."""
    tabla: TablaSimbolos = field(default_factory=TablaSimbolos)
    simbolo: dict = field(default_factory=dict)    # declaraciones, ScalarVar, ArrayVar, call -> Simbolo
    tipo: dict = field(default_factory=dict)       # nodo de expresión -> Tipo
    arg_array: dict = field(default_factory=dict)  # argumento que pasa un array -> su Simbolo
    globales: list = field(default_factory=list)   # variables globales, en orden (para .data)
    errores: list = field(default_factory=list)


def compatible(destino: Tipo, origen: Tipo) -> bool:
    """¿Puede guardarse (o pasarse, o devolverse) un valor 'origen' donde se espera 'destino'?"""
    if Tipo.ERROR in (destino, origen):
        return True
    return destino == origen or (destino is Tipo.INT and origen is Tipo.BOOL)


def _entero(texto: str) -> int:
    """Valor de un literal. Los desmesurados se recortan: int() falla a partir de 4300 cifras."""
    cifras = texto.lstrip("0") or "0"
    return int(cifras) if len(cifras) <= 10 else 10**10


def _abreviado(texto: str) -> str:
    return texto if len(texto) <= 20 else texto[:20] + "..."


def _solo_identificador(expresion):
    """Si la expresión es un identificador suelto devuelve su nodo ScalarVar; si no, None."""
    nodo = expresion
    while not isinstance(nodo, CMinusParser.ScalarVarContext) and nodo.getChildCount() == 1:
        nodo = nodo.getChild(0)
    return nodo if isinstance(nodo, CMinusParser.ScalarVarContext) else None


class AnalizadorSemantico(CMinusVisitor):

    def __init__(self):
        self.info = InfoSemantica()
        self.tabla = self.info.tabla
        self.funcion = None    # Simbolo de la función que se está analizando
        self.profundidad = 0   # bytes ocupados bajo s0 en su registro de activación

    # ---------------- utilidades ----------------

    def error(self, ctx, mensaje: str) -> Tipo:
        self.info.errores.append(ErrorSemantico(ctx.start.line, mensaje))
        return Tipo.ERROR

    def anota(self, ctx, tipo: Tipo) -> Tipo:
        self.info.tipo[ctx] = tipo
        return tipo

    def valor(self, ctx) -> Tipo:
        """Visita una expresión de la que se necesita el valor (no puede ser void)."""
        tipo = self.visit(ctx)
        if tipo is Tipo.VOID:
            return self.error(ctx, f"'{ctx.getText()}' es una llamada a una función void "
                                   "y no se puede usar como valor")
        return tipo

    def condicion(self, ctx) -> None:
        tipo = self.valor(ctx)
        if tipo is Tipo.CHAR:
            self.error(ctx, "una condición debe ser int o bool, no char")

    def numerico(self, ctx, operador: str) -> Tipo:
        tipo = self.valor(ctx)
        if tipo is Tipo.CHAR:
            return self.error(ctx, f"el operador {operador} no admite operandos char")
        return tipo

    def logico(self, ctx, operador: str) -> Tipo:
        tipo = self.valor(ctx)
        if tipo is Tipo.CHAR:
            return self.error(ctx, f"el operador {operador} requiere operandos bool o int")
        return tipo

    def reserva(self, tamano: int) -> int:
        """Reserva hueco en el registro de activación y devuelve su offset respecto a s0."""
        self.profundidad += tamano
        return -self.profundidad

    def declara(self, ctx, simbolo: Simbolo) -> None:
        anterior = self.tabla.declarar(simbolo)
        if anterior is None:
            return
        if anterior.predefinida:
            self.error(ctx, f"{simbolo.nombre} es una función predefinida "
                            "y no se puede volver a declarar")
        else:
            self.error(ctx, f"{simbolo.nombre} ya está declarado en este ámbito "
                            f"(línea {anterior.linea})")

    # ---------------- programa y declaraciones ----------------

    def visitProgram(self, ctx):
        declaraciones = ctx.declarationList().declaration()
        for declaracion in declaraciones:
            self.visit(declaracion)
        self.comprueba_main(declaraciones[-1])
        return None

    def comprueba_main(self, ultima) -> None:
        es_funcion = isinstance(ultima, CMinusParser.FunDeclContext)
        funcion = ultima.funDeclaration() if es_funcion else None
        correcta = (funcion is not None
                    and funcion.ID().getText() == "main"
                    and funcion.typeSpecifier().getText() == "void"
                    and isinstance(funcion.params(), CMinusParser.VoidParamsContext))
        if not correcta:
            self.error(ultima, "la última declaración del programa debe ser void main(void)")

    def declara_variable(self, ctx, categoria: Categoria, num_elementos: int):
        nombre = ctx.ID().getText()
        tipo = Tipo(ctx.typeSpecifier().getText())
        if tipo is Tipo.VOID:
            self.error(ctx, f"la variable {nombre} no puede ser de tipo void")
            tipo = Tipo.ERROR
        simbolo = Simbolo(nombre, categoria, tipo, ctx.start.line, num_elementos=num_elementos)
        if self.tabla.en_global:
            simbolo.es_global = True
            simbolo.etiqueta = f"g_{nombre}"
            self.info.globales.append(simbolo)
        else:
            simbolo.offset = self.reserva(simbolo.tamano)
        self.declara(ctx, simbolo)
        self.info.simbolo[ctx] = simbolo

    def visitScalarVarDecl(self, ctx):
        self.declara_variable(ctx, Categoria.VARIABLE, 1)

    def visitArrayVarDecl(self, ctx):
        tamano = _entero(ctx.size.text)
        if not 0 < tamano <= MAX_INT // PALABRA:
            self.error(ctx, f"tamaño no válido para el array {ctx.ID().getText()}: "
                            f"{_abreviado(ctx.size.text)}")
            tamano = 1
        self.declara_variable(ctx, Categoria.ARRAY, tamano)

    def visitFunDeclaration(self, ctx):
        nombre = ctx.ID().getText()
        funcion = Simbolo(nombre, Categoria.FUNCION, Tipo(ctx.typeSpecifier().getText()),
                          ctx.start.line, es_global=True,
                          etiqueta="main" if nombre == "main" else f"f_{nombre}")
        # Se declara antes de analizar el cuerpo para permitir la recursión
        self.declara(ctx, funcion)
        self.info.simbolo[ctx] = funcion

        self.funcion = funcion
        self.profundidad = 2 * PALABRA  # ra en -4(s0) y s0 anterior en -8(s0)
        self.tabla.abrir(nombre)
        params = ctx.params()
        lista = (params.paramList().param()
                 if isinstance(params, CMinusParser.ParamListParamsContext) else [])
        for posicion, param in enumerate(lista):
            self.declara_parametro(param, posicion)
        # Los parámetros y las variables del principio del cuerpo comparten ámbito
        self.cuerpo(ctx.compoundStmt())
        self.tabla.cerrar()
        funcion.tam_marco = (self.profundidad + 15) // 16 * 16  # sp alineado a 16
        self.funcion = None

    def declara_parametro(self, ctx, posicion: int) -> None:
        nombre = ctx.ID().getText()
        tipo = Tipo(ctx.typeSpecifier().getText())
        if tipo is Tipo.VOID:
            self.error(ctx, f"el parámetro {nombre} no puede ser de tipo void")
            tipo = Tipo.ERROR
        es_array = isinstance(ctx, CMinusParser.ArrayParamContext)
        categoria = Categoria.PARAMETRO_ARRAY if es_array else Categoria.PARAMETRO
        simbolo = Simbolo(nombre, categoria, tipo, ctx.start.line)
        if posicion < ARGS_EN_REGISTROS:
            simbolo.offset = self.reserva(PALABRA)  # el llamado copia aquí a0-a7
        else:
            simbolo.offset = PALABRA * (posicion - ARGS_EN_REGISTROS)  # lo deja el llamador
        self.declara(ctx, simbolo)
        self.funcion.parametros.append(simbolo)
        self.info.simbolo[ctx] = simbolo

    # ---------------- sentencias ----------------

    def cuerpo(self, ctx) -> None:
        """Declaraciones y sentencias de un bloque, en el ámbito ya abierto."""
        for declaracion in ctx.localDeclarations().varDeclaration():
            self.visit(declaracion)
        for sentencia in ctx.statementList().statement():
            self.visit(sentencia)

    def visitCompoundStmt(self, ctx):
        self.tabla.abrir(f"bloque (línea {ctx.start.line})")
        self.cuerpo(ctx)
        self.tabla.cerrar()

    def visitExpressionStmt(self, ctx):
        if ctx.expression():
            self.visit(ctx.expression())  # aquí sí vale una llamada void

    def visitSelectionStmt(self, ctx):
        self.condicion(ctx.cond)
        self.visit(ctx.thenBranch)
        if ctx.elseBranch:
            self.visit(ctx.elseBranch)

    def visitWhileStmt(self, ctx):
        self.condicion(ctx.cond)
        self.visit(ctx.body)

    def visitForStmt(self, ctx):
        if ctx.init:
            self.visit(ctx.init)
        if ctx.cond:
            self.condicion(ctx.cond)
        if ctx.step:
            self.visit(ctx.step)
        self.visit(ctx.body)

    def visitReturnStmt(self, ctx):
        esperado = self.funcion.tipo
        nombre = self.funcion.nombre
        if ctx.expression() is None:
            if esperado is not Tipo.VOID:
                self.error(ctx, f"la función {nombre} es {esperado.value} "
                                "y su return debe devolver un valor")
        elif esperado is Tipo.VOID:
            self.visit(ctx.expression())
            self.error(ctx, f"la función {nombre} es void y no puede devolver un valor")
        else:
            tipo = self.valor(ctx.expression())
            if not compatible(esperado, tipo):
                self.error(ctx, f"la función {nombre} debe devolver {esperado.value}, "
                                f"no {tipo.value}")

    # ---------------- expresiones ----------------

    def visitAssignExpr(self, ctx):
        destino = self.visit_destino(ctx.var())
        origen = self.valor(ctx.expression())
        if not compatible(destino, origen):
            self.error(ctx, f"no se puede asignar un valor {origen.value} "
                            f"a una variable {destino.value}")
            return self.anota(ctx, Tipo.ERROR)
        return self.anota(ctx, destino)  # permite a = b = 7

    def visit_destino(self, ctx) -> Tipo:
        if isinstance(ctx, CMinusParser.ScalarVarContext):
            simbolo = self.tabla.buscar(ctx.ID().getText())
            if simbolo is not None and simbolo.es_array:
                return self.error(ctx, f"no se puede asignar a un array completo "
                                       f"({simbolo.nombre}); falta el índice")
        return self.visit(ctx)

    def visitSimpleLogicExpr(self, ctx):
        return self.anota(ctx, self.visit(ctx.logicOrExpression()))

    def binaria_logica(self, ctx, izquierda, derecha, operador: str) -> Tipo:
        tipos = (self.logico(izquierda, operador), self.logico(derecha, operador))
        return self.anota(ctx, Tipo.ERROR if Tipo.ERROR in tipos else Tipo.BOOL)

    def visitOrExpr(self, ctx):
        return self.binaria_logica(ctx, ctx.logicOrExpression(), ctx.logicAndExpression(), "||")

    def visitOrPassThrough(self, ctx):
        return self.anota(ctx, self.visit(ctx.logicAndExpression()))

    def visitAndExpr(self, ctx):
        return self.binaria_logica(ctx, ctx.logicAndExpression(), ctx.simpleExpression(), "&&")

    def visitAndPassThrough(self, ctx):
        return self.anota(ctx, self.visit(ctx.simpleExpression()))

    def visitSimpleExpression(self, ctx):
        operandos = ctx.additiveExpression()
        if ctx.relop() is None:
            return self.anota(ctx, self.visit(operandos[0]))
        izq, der = self.valor(operandos[0]), self.valor(operandos[1])
        if Tipo.ERROR in (izq, der):
            return self.anota(ctx, Tipo.ERROR)
        if not (izq in NUMERICOS and der in NUMERICOS or izq is der is Tipo.CHAR):
            self.error(ctx, f"no se pueden comparar {izq.value} y {der.value} "
                            f"con {ctx.relop().getText()}")
            return self.anota(ctx, Tipo.ERROR)
        return self.anota(ctx, Tipo.BOOL)

    def binaria_aritmetica(self, ctx, izquierda, derecha, operador: str) -> Tipo:
        tipos = (self.numerico(izquierda, operador), self.numerico(derecha, operador))
        return self.anota(ctx, Tipo.ERROR if Tipo.ERROR in tipos else Tipo.INT)

    def visitAddExpr(self, ctx):
        return self.binaria_aritmetica(ctx, ctx.additiveExpression(), ctx.term(),
                                       ctx.addop().getText())

    def visitAddPassThrough(self, ctx):
        return self.anota(ctx, self.visit(ctx.term()))

    def visitMulExpr(self, ctx):
        return self.binaria_aritmetica(ctx, ctx.term(), ctx.unaryExpression(),
                                       ctx.mulop().getText())

    def visitMulPassThrough(self, ctx):
        return self.anota(ctx, self.visit(ctx.unaryExpression()))

    def visitUnaryOpExpr(self, ctx):
        if ctx.op.type == CMinusParser.NOT:
            tipo = self.logico(ctx.unaryExpression(), "!")
            resultado = Tipo.BOOL
        else:
            tipo = self.numerico(ctx.unaryExpression(), "- unario")
            resultado = Tipo.INT
        return self.anota(ctx, Tipo.ERROR if tipo is Tipo.ERROR else resultado)

    def visitUnaryPassThrough(self, ctx):
        return self.anota(ctx, self.visit(ctx.factor()))

    def visitParenFactor(self, ctx):
        return self.anota(ctx, self.visit(ctx.expression()))

    def visitVarFactor(self, ctx):
        return self.anota(ctx, self.visit(ctx.var()))

    def visitCallFactor(self, ctx):
        return self.anota(ctx, self.visit(ctx.call()))

    def visitNumFactor(self, ctx):
        numero = _entero(ctx.NUM().getText())
        # -2147483648 es válido aunque 2147483648 por sí solo no lo sea
        negado = (isinstance(ctx.parentCtx.parentCtx, CMinusParser.UnaryOpExprContext)
                  and ctx.parentCtx.parentCtx.op.type == CMinusParser.MINUS)
        if numero > MAX_INT + (1 if negado else 0):
            self.error(ctx, f"el número {_abreviado(ctx.NUM().getText())} "
                            "no cabe en un entero de 32 bits")
        return self.anota(ctx, Tipo.INT)

    def visitCharFactor(self, ctx):
        return self.anota(ctx, Tipo.CHAR)

    def visitTrueFactor(self, ctx):
        return self.anota(ctx, Tipo.BOOL)

    def visitFalseFactor(self, ctx):
        return self.anota(ctx, Tipo.BOOL)

    # ---------------- variables y llamadas ----------------

    def resuelve_variable(self, ctx):
        """Busca el nombre de un ScalarVar/ArrayVar y comprueba que sea una variable."""
        nombre = ctx.ID().getText()
        simbolo = self.tabla.buscar(nombre)
        if simbolo is None:
            self.error(ctx, f"la variable {nombre} no está declarada")
        elif simbolo.es_funcion:
            self.error(ctx, f"{nombre} es una función y no se puede usar como variable")
            simbolo = None
        else:
            self.info.simbolo[ctx] = simbolo
        return simbolo

    def visitScalarVar(self, ctx):
        simbolo = self.resuelve_variable(ctx)
        if simbolo is None:
            return self.anota(ctx, Tipo.ERROR)
        if simbolo.es_array:
            return self.anota(ctx, self.error(
                ctx, f"el array {simbolo.nombre} debe usarse con un índice"))
        return self.anota(ctx, simbolo.tipo)

    def visitArrayVar(self, ctx):
        simbolo = self.resuelve_variable(ctx)
        indice = self.valor(ctx.expression())
        if indice is Tipo.CHAR:
            self.error(ctx, "el índice de un array debe ser un entero")
        if simbolo is None:
            return self.anota(ctx, Tipo.ERROR)
        if not simbolo.es_array:
            return self.anota(ctx, self.error(
                ctx, f"{simbolo.nombre} no es un array y no se puede indexar"))
        return self.anota(ctx, simbolo.tipo)

    def visitCall(self, ctx):
        nombre = ctx.ID().getText()
        lista = ctx.args().argList()
        argumentos = lista.expression() if lista else []
        funcion = self.tabla.buscar(nombre)
        # Una función redeclarada no entra en la tabla: sus llamadas recursivas deben
        # comprobarse contra su propia cabecera (salvo que una variable local la oculte)
        if nombre == self.funcion.nombre and (funcion is None or funcion.es_global):
            funcion = self.funcion

        if funcion is None or not funcion.es_funcion:
            if funcion is None:
                self.error(ctx, f"la función {nombre} no está declarada")
            else:
                self.error(ctx, f"{nombre} no es una función y no se puede llamar")
            for argumento in argumentos:
                self.argumento_sin_parametro(argumento)
            return self.anota(ctx, Tipo.ERROR)

        self.info.simbolo[ctx] = funcion
        if len(argumentos) != len(funcion.parametros):
            self.error(ctx, f"la función {nombre} espera {len(funcion.parametros)} "
                            f"argumento(s) y recibe {len(argumentos)}")
            for argumento in argumentos:
                self.argumento_sin_parametro(argumento)
        elif nombre == "output" and funcion.predefinida:
            self.valor(argumentos[0])  # muestra int, char o bool
        else:
            for posicion, (param, argumento) in enumerate(zip(funcion.parametros, argumentos), 1):
                self.comprueba_argumento(nombre, posicion, param, argumento)
        return self.anota(ctx, funcion.tipo)

    def argumento_sin_parametro(self, argumento) -> None:
        """Revisa un argumento cuando no se sabe con qué parámetro se corresponde."""
        identificador = _solo_identificador(argumento)
        if identificador is not None:
            simbolo = self.tabla.buscar(identificador.ID().getText())
            if simbolo is not None and simbolo.es_array:
                return  # podría ir a un parámetro array: no se exige índice
        self.valor(argumento)

    def comprueba_argumento(self, funcion: str, posicion: int, param: Simbolo, argumento) -> None:
        donde = f"el argumento {posicion} de {funcion}"
        if not param.es_array:
            tipo = self.valor(argumento)
            if not compatible(param.tipo, tipo):
                self.error(argumento, f"{donde} debe ser {param.tipo.value}, no {tipo.value}")
            return

        identificador = _solo_identificador(argumento)
        if identificador is None:
            antes = len(self.info.errores)
            self.visit(argumento)
            if len(self.info.errores) == antes:  # sin repetir un error ya dado dentro
                self.error(argumento, f"{donde} debe ser un array")
            return
        simbolo = self.resuelve_variable(identificador)
        if simbolo is None:
            return
        if not simbolo.es_array:
            self.error(argumento, f"{donde} debe ser un array y {simbolo.nombre} no lo es")
        elif Tipo.ERROR not in (param.tipo, simbolo.tipo) and simbolo.tipo is not param.tipo:
            self.error(argumento, f"{donde} debe ser un array de {param.tipo.value}, "
                                  f"no de {simbolo.tipo.value}")
        else:
            self.info.arg_array[argumento] = simbolo


def analizar_semantica(arbol) -> InfoSemantica:
    """Analiza un árbol 'program' sin errores sintácticos."""
    analizador = AnalizadorSemantico()
    analizador.visit(arbol)
    analizador.info.errores.sort(key=lambda e: e.linea)
    return analizador.info
