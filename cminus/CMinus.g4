grammar CMinus;

// --- REGLAS SINTÁCTICAS (Parser) ---

program
    : declarationList EOF
    ;

declarationList
    : declaration+
    ;

declaration
    : varDeclaration                                                        # VarDecl
    | funDeclaration                                                        # FunDecl
    ;

varDeclaration
    : typeSpecifier ID SEMI                                                 # ScalarVarDecl
    | typeSpecifier ID LBRACK size=NUM RBRACK SEMI                          # ArrayVarDecl
    ;

typeSpecifier
    : INT                                                                   # IntType
    | VOID                                                                  # VoidType
    | CHAR                                                                  # CharType      // Extensión A
    | BOOL                                                                  # BoolType      // Extensión B
    ;

funDeclaration
    : typeSpecifier ID LPAREN params RPAREN compoundStmt
    ;

params
    : paramList                                                             # ParamListParams
    | VOID                                                                  # VoidParams
    ;

paramList
    : param (COMMA param)*
    ;

param
    : typeSpecifier ID                                                      # ScalarParam
    | typeSpecifier ID LBRACK RBRACK                                        # ArrayParam
    ;

compoundStmt
    : LBRACE localDeclarations statementList RBRACE
    ;

localDeclarations
    : varDeclaration*
    ;

statementList
    : statement*
    ;

statement
    : expressionStmt                                                        # ExprStmt
    | compoundStmt                                                          # BlockStmt
    | selectionStmt                                                         # SelectionStatement
    | iterationStmt                                                         # IterationStatement
    | returnStmt                                                            # ReturnStatement
    ;

expressionStmt
    : expression? SEMI
    ;

selectionStmt
    : IF LPAREN cond=expression RPAREN thenBranch=statement (ELSE elseBranch=statement)?
    ;

iterationStmt
    : WHILE LPAREN cond=expression RPAREN body=statement                    # WhileStmt
    // Extensión A: las tres partes son opcionales, como en C (for (;;) es válido)
    | FOR LPAREN init=expression? SEMI cond=expression? SEMI step=expression? RPAREN body=statement # ForStmt
    ;

returnStmt
    : RETURN expression? SEMI
    ;

expression
    : var ASSIGN value=expression                                           # AssignExpr
    | logicOrExpression                                                     # SimpleLogicExpr
    ;

// Extensión B: dos niveles nuevos por encima de los relacionales.
// Menor precedencia ||, después &&; ambos asociativos por la izquierda.
logicOrExpression
    : left=logicOrExpression OR right=logicAndExpression                    # OrExpr
    | logicAndExpression                                                    # OrPassThrough
    ;

logicAndExpression
    : left=logicAndExpression AND right=simpleExpression                    # AndExpr
    | simpleExpression                                                      # AndPassThrough
    ;

var
    : ID                                                                    # ScalarVar
    | ID LBRACK index=expression RBRACK                                     # ArrayVar
    ;

simpleExpression
    : left=additiveExpression (op=relop right=additiveExpression)?
    ;

relop
    : LE | LT | GT | GE | EQ | NE
    ;

additiveExpression
    : left=additiveExpression op=addop right=term                           # AddExpr
    | term                                                                  # AddPassThrough
    ;

addop
    : PLUS | MINUS
    ;

term
    : left=term op=mulop right=unaryExpression                              # MulExpr
    | unaryExpression                                                       # MulPassThrough
    ;

mulop
    : TIMES | DIV
    | MOD       // Extensión A: misma precedencia que * y /
    ;

// Extensiones A y B: operadores unarios prefijos (menos unario y negación lógica).
// Más precedencia que los multiplicativos; recursiva por la derecha para - -x o !!a.
unaryExpression
    : op=(MINUS | NOT) operand=unaryExpression                              # UnaryOpExpr
    | factor                                                                # UnaryPassThrough
    ;

factor
    : LPAREN expression RPAREN                                              # ParenFactor
    | var                                                                   # VarFactor
    | call                                                                  # CallFactor
    | NUM                                                                   # NumFactor
    | CHAR_LIT                                                              # CharFactor    // Extensión A
    | TRUE                                                                  # TrueFactor    // Extensión B
    | FALSE                                                                 # FalseFactor   // Extensión B
    ;

call
    : ID LPAREN args RPAREN
    ;

args
    : argList?
    ;

argList
    : expression (COMMA expression)*
    ;


// --- REGLAS LÉXICAS (Tokens) ---

ELSE   : 'else';
IF     : 'if';
INT    : 'int';
RETURN : 'return';
VOID   : 'void';
WHILE  : 'while';

// Palabras reservadas de las extensiones: ANTES de ID para que no se lean como identificadores
FOR    : 'for';    // Extensión A
CHAR   : 'char';   // Extensión A
BOOL   : 'bool';   // Extensión B
TRUE   : 'true';   // Extensión B
FALSE  : 'false';  // Extensión B

PLUS   : '+';
MINUS  : '-';
TIMES  : '*';
DIV    : '/';
MOD    : '%';      // Extensión A
AND    : '&&';     // Extensión B
OR     : '||';     // Extensión B
NOT    : '!';      // Extensión B ('!=' sigue siendo NE: ANTLR toma el token más largo)
LT     : '<';
LE     : '<=';
GT     : '>';
GE     : '>=';
EQ     : '==';
NE     : '!=';
ASSIGN : '=';
SEMI   : ';';
COMMA  : ',';
LPAREN : '(';
RPAREN : ')';
LBRACK : '[';
RBRACK : ']';
LBRACE : '{';
RBRACE : '}';

ID     : [a-zA-Z]+ ;
NUM    : [0-9]+ ;

// Extensión A: literal de carácter: un carácter o una secuencia de escape entre comillas simples.
// 'ab', '' o 'a sin cerrar no encajan en ninguna regla -> error léxico.
CHAR_LIT : '\'' ( ~['\\\r\n] | ESCAPE ) '\'' ;
fragment ESCAPE : '\\' [ntr0'\\] ;

WS     : [ \t\r\n]+ -> skip ;
COMMENT: '/*' .*? '*/' -> skip ;