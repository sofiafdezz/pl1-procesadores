/* ERRORES: 3 8 10 */
int f(int a) { return a; }
int f(int a, int b) { if (a) return f(a - 1, b); return b; }
void g(void) { }
int x;
void h(void)
{
    int h; h(1);
}
int x(int n) { return x(n); }
void main(void) { }
