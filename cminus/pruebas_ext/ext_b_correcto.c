/* Extensión B - caso correcto
   Cubre: &&, ||, !, tipo bool y literales true/false */
bool activo;

bool enRango(int x, int lo, int hi)
{
    return lo <= x && x <= hi;
}

bool esPar(int n)
{
    return !(n % 2 == 1);
}

void main(void)
{
    bool a; bool b; int n;
    a = true;
    b = false;
    activo = a || b;
    n = 15;

    /* precedencia: ! > relacionales > && > ||
       a || b && !a  se agrupa como  a || (b && (!a)) */
    if (a || b && !a)
        output(1);

    /* encadenados: asocian a la izquierda */
    if (a && b && activo) output(2);
    if (a || b || activo) output(3);

    /* ! doble, ! sobre paréntesis y combinado con relacionales */
    b = !!a;
    b = !(a && b);
    if (n > 10 && n < 20 || n == 0)
        output(4);

    /* bool en while, parámetros y llamadas */
    while (!b && enRango(n, 0, 20)) {
        n = n - 1;
        b = esPar(n) || n < 5;
    }

    /* equivalente correcto de prueba10.c */
    if (10 < n && n < 20)
        output(1);
}
