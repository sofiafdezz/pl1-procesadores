grammar CMinus;

// --- REGLAS SINTÁCTICAS (Parser) ---

program
    : declarationList EOF
    ;

declarationList
    : declaration+
    ;

declaration
    : varDeclaration
    | funDeclaration
    ;

varDeclaration
    : typeSpecifier ID SEMI
    | typeSpecifier ID LBRACK NUM RBRACK SEMI
    ;

typeSpecifier
    : INT
    | VOID
    | CHAR      // Extensión A
    | BOOL      // Extensión B
    ;

funDeclaration
    : typeSpecifier ID LPAREN params RPAREN compoundStmt
    ;

params
    : paramList
    | VOID
    ;

paramList
    : param (COMMA param)*
    ;

param
    : typeSpecifier ID
    | typeSpecifier ID LBRACK RBRACK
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
    : expressionStmt
    | compoundStmt
    | selectionStmt
    | iterationStmt
    | returnStmt
    ;

expressionStmt
    : expression? SEMI
    ;

selectionStmt
    : IF LPAREN expression RPAREN statement (ELSE statement)?
    ;

iterationStmt
    : WHILE LPAREN expression RPAREN statement
    // Extensión A: las tres partes son opcionales, como en C (for (;;) es válido)
    | FOR LPAREN expression? SEMI expression? SEMI expression? RPAREN statement
    ;

returnStmt
    : RETURN expression? SEMI
    ;

expression
    : var ASSIGN expression
    | logicOrExpression
    ;

// Extensión B: dos niveles nuevos por encima de los relacionales.
// Menor precedencia ||, después &&; ambos asociativos por la izquierda.
logicOrExpression
    : logicOrExpression OR logicAndExpression
    | logicAndExpression
    ;

logicAndExpression
    : logicAndExpression AND simpleExpression
    | simpleExpression
    ;

var
    : ID
    | ID LBRACK expression RBRACK
    ;

simpleExpression
    : additiveExpression (relop additiveExpression)?
    ;

relop
    : LE | LT | GT | GE | EQ | NE
    ;

additiveExpression
    : additiveExpression addop term
    | term
    ;

addop
    : PLUS | MINUS
    ;

term
    : term mulop unaryExpression
    | unaryExpression
    ;

mulop
    : TIMES | DIV
    | MOD       // Extensión A: misma precedencia que * y /
    ;

// Extensiones A y B: operadores unarios prefijos (menos unario y negación lógica).
// Más precedencia que los multiplicativos; recursiva por la derecha para - -x o !!a.
unaryExpression
    : (MINUS | NOT) unaryExpression
    | factor
    ;

factor
    : LPAREN expression RPAREN
    | var
    | call
    | NUM
    | CHAR_LIT  // Extensión A
    | TRUE      // Extensión B
    | FALSE     // Extensión B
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