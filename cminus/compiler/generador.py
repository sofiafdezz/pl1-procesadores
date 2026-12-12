"""
Generador de código ensamblador RISC-V (RV32IM) para C−.

Cumple el contrato definido en CONTRATO.md:
- M2: .data, arranque, expresiones, cortocircuito lógico, asignación escalar,
      if/else, while, for y output.
- M3: prólogo/epílogo completo de funciones, llamadas (call), return y arrays.
"""

from CMinusParser import CMinusParser
from CMinusVisitor import CMinusVisitor
from compiler.simbolos import PALABRA, Tipo


class ErrorGeneracion(Exception):
    """Error controlado durante la generación de código (p. ej. característica opcional)."""


class GeneradorRISCV(CMinusVisitor):

    def __init__(self, info):
        self.info = info
        self.lineas: list[str] = []
        self.contador_etiquetas = 0
        self.funcion_actual = None
        self.necesita_error_indice = False

    # ---------------- utilidades de emisión y etiquetas ----------------

    def emit(self, instruccion: str = "") -> None:
        if not instruccion:
            self.lineas.append("")
        elif instruccion.endswith(":") or instruccion.startswith("#") or instruccion.startswith("."):
            self.lineas.append(instruccion)
        else:
            self.lineas.append(f"        {instruccion}")

    def nueva_etiqueta(self, prefijo: str) -> str:
        self.contador_etiquetas += 1
        return f"L_{prefijo}_{self.contador_etiquetas}"

    @staticmethod
    def _cabe_12_bits(valor: int) -> bool:
        return -2048 <= valor <= 2047

    def _emit_addi(self, rd: str, rs1: str, imm: int) -> None:
        if imm == 0 and rd == rs1:
            return
        if self._cabe_12_bits(imm):
            self.emit(f"addi {rd}, {rs1}, {imm}")
        else:
            self.emit(f"li   t6, {imm}")
            self.emit(f"add  {rd}, {rs1}, t6")

    def _emit_lw(self, rd: str, offset: int, base: str) -> None:
        if self._cabe_12_bits(offset):
            self.emit(f"lw   {rd}, {offset}({base})")
        else:
            self.emit(f"li   t6, {offset}")
            self.emit(f"add  t6, {base}, t6")
            self.emit(f"lw   {rd}, 0(t6)")

    def _emit_sw(self, rs: str, offset: int, base: str) -> None:
        if self._cabe_12_bits(offset):
            self.emit(f"sw   {rs}, {offset}({base})")
        else:
            self.emit(f"li   t6, {offset}")
            self.emit(f"add  t6, {base}, t6")
            self.emit(f"sw   {rs}, 0(t6)")

    def _apilar_t0(self) -> None:
        self.emit("addi sp, sp, -4")
        self.emit("sw   t0, 0(sp)")

    def _desapilar_a_t1(self) -> None:
        self.emit("lw   t1, 0(sp)")
        self.emit("addi sp, sp, 4")

    # ---------------- programa, .data y arranque ----------------

    def visitProgram(self, ctx):
        # 1. Segmento .data (variables globales en orden de declaración)
        if self.info.globales:
            self.emit(".data")
            for sim in self.info.globales:
                self.emit(f"{sim.etiqueta}: .zero {sim.tamano}")
            self.emit("")

        # 2. Segmento .text y rutina de arranque para Ripes
        self.emit(".text")
        self.emit("call main")
        self.emit("li   a7, 10")
        self.emit("ecall")
        self.emit("")

        # 3. Declaraciones de funciones
        for decl in ctx.declarationList().declaration():
            if isinstance(decl, CMinusParser.FunDeclContext):
                self.visit(decl)

        # 4. Rutina común de error de índice de array (si M3 la activa)
        if self.necesita_error_indice:
            self.emit("error_indice:")
            self.emit("li   a0, 1")
            self.emit("li   a7, 93")
            self.emit("ecall")

        return "\n".join(self.lineas) + "\n"

    # ---------------- funciones (prólogo/epílogo base) ----------------

    def visitFunDeclaration(self, ctx):
        funcion = self.info.simbolo[ctx]
        self.funcion_actual = funcion
        T = funcion.tam_marco

        self.emit(f"{funcion.etiqueta}:")
        self._emit_addi("sp", "sp", -T)
        self._emit_sw("ra", T - 4, "sp")
        self._emit_sw("s0", T - 8, "sp")
        self._emit_addi("s0", "sp", T)

        # TODO (M3): guardar parámetros recibidos en a0-a7 en sus offsets de s0:
        # for i, param in enumerate(funcion.parametros[:8]):
        #     self._emit_sw(f"a{i}", param.offset, "s0")

        self.visit(ctx.compoundStmt())

        self.emit(f"{funcion.etiqueta}_fin:")
        self._emit_lw("ra", -4, "s0")
        self._emit_lw("t0", -8, "s0")
        self.emit("mv   sp, s0")
        self.emit("mv   s0, t0")
        self.emit("ret")
        self.emit("")

        self.funcion_actual = None

    # ---------------- bloques y sentencias ----------------

    def visitCompoundStmt(self, ctx):
        # Las variables locales ya tienen offset reservado en el marco de la función
        for stmt in ctx.statementList().statement():
            self.visit(stmt)

    def visitBlockStmt(self, ctx):
        self.visit(ctx.compoundStmt())

    def visitExprStmt(self, ctx):
        self.visit(ctx.expressionStmt())

    def visitExpressionStmt(self, ctx):
        if ctx.expression():
            self.visit(ctx.expression())

    def visitSelectionStatement(self, ctx):
        self.visit(ctx.selectionStmt())

    def visitSelectionStmt(self, ctx):
        etq_else = self.nueva_etiqueta("else")
        etq_fin = self.nueva_etiqueta("endif")

        self.visit(ctx.cond)
        if ctx.elseBranch:
            self.emit(f"beqz t0, {etq_else}")
            self.visit(ctx.thenBranch)
            self.emit(f"j    {etq_fin}")
            self.emit(f"{etq_else}:")
            self.visit(ctx.elseBranch)
            self.emit(f"{etq_fin}:")
        else:
            self.emit(f"beqz t0, {etq_fin}")
            self.visit(ctx.thenBranch)
            self.emit(f"{etq_fin}:")

    def visitIterationStatement(self, ctx):
        self.visit(ctx.iterationStmt())

    def visitWhileStmt(self, ctx):
        etq_inicio = self.nueva_etiqueta("while")
        etq_fin = self.nueva_etiqueta("endwhile")

        self.emit(f"{etq_inicio}:")
        self.visit(ctx.cond)
        self.emit(f"beqz t0, {etq_fin}")
        self.visit(ctx.body)
        self.emit(f"j    {etq_inicio}")
        self.emit(f"{etq_fin}:")

    def visitForStmt(self, ctx):
        etq_cond = self.nueva_etiqueta("for_cond")
        etq_fin = self.nueva_etiqueta("endfor")

        if ctx.init:
            self.visit(ctx.init)

        self.emit(f"{etq_cond}:")
        if ctx.cond:
            self.visit(ctx.cond)
            self.emit(f"beqz t0, {etq_fin}")

        self.visit(ctx.body)

        if ctx.step:
            self.visit(ctx.step)

        self.emit(f"j    {etq_cond}")
        self.emit(f"{etq_fin}:")

    def visitReturnStatement(self, ctx):
        self.visit(ctx.returnStmt())

    def visitReturnStmt(self, ctx):
        # TODO (M3): si ctx.expression() existe, evaluarlo (t0) y mover a a0
        if ctx.expression():
            self.visit(ctx.expression())
            self.emit("mv   a0, t0")
        self.emit(f"j    {self.funcion_actual.etiqueta}_fin")

    # ---------------- asignaciones y variables ----------------

    def visitAssignExpr(self, ctx):
        var_ctx = ctx.var()
        if isinstance(var_ctx, CMinusParser.ScalarVarContext):
            sim = self.info.simbolo[var_ctx]
            self.visit(ctx.value)  # deja el resultado en t0
            if sim.es_global:
                self.emit(f"la   t1, {sim.etiqueta}")
                self.emit("sw   t0, 0(t1)")
            else:
                self._emit_sw("t0", sim.offset, "s0")
            # t0 conserva el valor asignado (soporta a = b = 7)
        else:
            # TODO (M3): asignación a elemento de array v[i] = e
            # Calcular dirección en t0, apilar, evaluar ctx.value en t0, desapilar dirección en t1, sw t0, 0(t1)
            raise NotImplementedError("Asignación a array pendiente de M3")

    def visitScalarVar(self, ctx):
        sim = self.info.simbolo[ctx]
        if sim.es_global:
            self.emit(f"la   t1, {sim.etiqueta}")
            self.emit("lw   t0, 0(t1)")
        else:
            self._emit_lw("t0", sim.offset, "s0")

    def visitArrayVar(self, ctx):
        # TODO (M3): lectura de elemento de array v[i] -> t0
        raise NotImplementedError("Acceso a array pendiente de M3")

    # ---------------- expresiones lógicas (cortocircuito) ----------------

    def visitSimpleLogicExpr(self, ctx):
        self.visit(ctx.logicOrExpression())

    def visitOrPassThrough(self, ctx):
        self.visit(ctx.logicAndExpression())

    def visitOrExpr(self, ctx):
        etq_true = self.nueva_etiqueta("or_true")
        etq_fin = self.nueva_etiqueta("or_end")

        self.visit(ctx.left)
        self.emit(f"bnez t0, {etq_true}")  # cortocircuito: si izquierda != 0, resultado 1
        self.visit(ctx.right)
        self.emit("snez t0, t0")
        self.emit(f"j    {etq_fin}")
        self.emit(f"{etq_true}:")
        self.emit("li   t0, 1")
        self.emit(f"{etq_fin}:")

    def visitAndPassThrough(self, ctx):
        self.visit(ctx.simpleExpression())

    def visitAndExpr(self, ctx):
        etq_false = self.nueva_etiqueta("and_false")
        etq_fin = self.nueva_etiqueta("and_end")

        self.visit(ctx.left)
        self.emit(f"beqz t0, {etq_false}")  # cortocircuito: si izquierda == 0, resultado 0
        self.visit(ctx.right)
        self.emit("snez t0, t0")
        self.emit(f"j    {etq_fin}")
        self.emit(f"{etq_false}:")
        self.emit("li   t0, 0")
        self.emit(f"{etq_fin}:")

    # ---------------- expresiones relacionales y aritméticas ----------------

    def visitSimpleExpression(self, ctx):
        operandos = ctx.additiveExpression()
        if ctx.relop() is None:
            self.visit(operandos[0])
            return

        self.visit(operandos[0])
        self._apilar_t0()
        self.visit(operandos[1])
        self._desapilar_a_t1()  # t1 = izquierda, t0 = derecha

        op = ctx.relop().getText()
        if op == "<":
            self.emit("slt  t0, t1, t0")
        elif op == ">":
            self.emit("slt  t0, t0, t1")
        elif op == "<=":
            self.emit("slt  t0, t0, t1")
            self.emit("xori t0, t0, 1")
        elif op == ">=":
            self.emit("slt  t0, t1, t0")
            self.emit("xori t0, t0, 1")
        elif op == "==":
            self.emit("sub  t0, t1, t0")
            self.emit("seqz t0, t0")
        elif op == "!=":
            self.emit("sub  t0, t1, t0")
            self.emit("snez t0, t0")

    def visitAddPassThrough(self, ctx):
        self.visit(ctx.term())

    def visitAddExpr(self, ctx):
        self.visit(ctx.left)
        self._apilar_t0()
        self.visit(ctx.right)
        self._desapilar_a_t1()  # t1 = izquierda, t0 = derecha

        op = ctx.addop().getText()
        if op == "+":
            self.emit("add  t0, t1, t0")
        else:
            self.emit("sub  t0, t1, t0")

    def visitMulPassThrough(self, ctx):
        self.visit(ctx.unaryExpression())

    def visitMulExpr(self, ctx):
        self.visit(ctx.left)
        self._apilar_t0()
        self.visit(ctx.right)
        self._desapilar_a_t1()  # t1 = izquierda, t0 = derecha

        op = ctx.mulop().getText()
        if op == "*":
            self.emit("mul  t0, t1, t0")
        elif op == "/":
            self.emit("div  t0, t1, t0")
        elif op == "%":
            self.emit("rem  t0, t1, t0")

    def visitUnaryPassThrough(self, ctx):
        self.visit(ctx.factor())

    def visitUnaryOpExpr(self, ctx):
        self.visit(ctx.operand)
        if ctx.op.type == CMinusParser.MINUS:
            self.emit("neg  t0, t0")
        else:  # NOT ('!')
            self.emit("seqz t0, t0")

    # ---------------- factores y literales ----------------

    def visitParenFactor(self, ctx):
        self.visit(ctx.expression())

    def visitVarFactor(self, ctx):
        self.visit(ctx.var())

    def visitCallFactor(self, ctx):
        self.visit(ctx.call())

    def visitNumFactor(self, ctx):
        self.emit(f"li   t0, {int(ctx.NUM().getText())}")

    def visitTrueFactor(self, ctx):
        self.emit("li   t0, 1")

    def visitFalseFactor(self, ctx):
        self.emit("li   t0, 0")

    def visitCharFactor(self, ctx):
        texto = ctx.CHAR_LIT().getText()[1:-1]  # quitar comillas simples
        escapes = {
            r"\n": 10,
            r"\t": 9,
            r"\r": 13,
            r"\0": 0,
            r"\'": 39,
            r"\\": 92,
        }
        codigo = escapes[texto] if texto in escapes else ord(texto)
        self.emit(f"li   t0, {codigo}")

    # ---------------- llamadas (output/input en M2; resto en M3) ----------------

    def visitCall(self, ctx):
        sim = self.info.simbolo[ctx]
        nombre = sim.nombre

        if sim.predefinida and nombre == "output":
            arg = ctx.args().argList().expression()[0]
            tipo_arg = self.info.tipo.get(arg)
            self.visit(arg)  # valor en t0
            self.emit("mv   a0, t0")
            if tipo_arg is Tipo.CHAR:
                self.emit("li   a7, 11")
            else:
                self.emit("li   a7, 1")
            self.emit("ecall")
            # Salto de línea obligatorio tras output
            self.emit("li   a0, 10")
            self.emit("li   a7, 11")
            self.emit("ecall")
            return

        if sim.predefinida and nombre == "input":
            raise ErrorGeneracion("La función input() es opcional y no está implementada en el generador.")

        # TODO (M3): llamadas a funciones definidas por el usuario (sección 5 de CONTRATO.md)
        raise NotImplementedError(f"Llamada a función '{nombre}' pendiente de M3")


def generar(arbol, info) -> str:
    generador = GeneradorRISCV(info)
    return generador.visit(arbol)