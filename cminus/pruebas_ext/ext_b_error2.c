/* Extensión B - caso erróneo 2 (SINTÁCTICO)
   Error esperado: ! es unario, no puede usarse como operador binario (línea 7) */
void main(void)
{
    bool a; bool b;
    a = true;
    b = a ! false;
    if (b) output(1);
}
