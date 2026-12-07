/* ERRORES: 3 4 4 9 10 11 12 */
void nada(void) { return; }
int sinValor(void) { return; }
void h(void v, void w[]) { }
void main(void)
{
    int n;
    nada();
    h(n, n);
    if (nada()) output(1);
    n = 1 + nada();
    output(nada());
}
