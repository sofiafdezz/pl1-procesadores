/* Extensión B - caso erróneo 1 (SINTÁCTICO)
   Error esperado: dos operadores lógicos binarios seguidos (línea 7) */
void main(void)
{
    bool a; bool b;
    a = true;
    b = a && || false;
    if (b) output(1);
}
