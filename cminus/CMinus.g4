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
    ;

returnStmt
    : RETURN expression? SEMI
    ;

expression
    : var ASSIGN expression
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
    : term mulop factor
    | factor
    ;

mulop
    : TIMES | DIV
    ;

factor
    : LPAREN expression RPAREN
    | var
    | call
    | NUM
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

PLUS   : '+';
MINUS  : '-';
TIMES  : '*';
DIV    : '/';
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

WS     : [ \t\r\n]+ -> skip ;
COMMENT: '/*' .*? '*/' -> skip ;