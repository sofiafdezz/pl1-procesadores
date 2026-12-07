/* ERRORES: 8 8 9 10 11 11 */
int v[3];
int f(int a, int b) { return a; }
void nada(void) { }
void main(void)
{
    int x;
    x = f(noDeclarada);
    noExiste(v);
    x = f(v);
    f(nada(), 1, 2);
}
