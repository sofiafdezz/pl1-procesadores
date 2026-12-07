/* ERRORES: ninguno */
int n;
int fact(int n)
{
    if (n <= 1) return 1;
    return n * fact(n - 1);
}
void nueve(int a, int b, int c, int d, int e, int f, int g, int h, int i)
{
    int input;
    input = a + i;
    output(input);
}
void main(void)
{
    n = fact(5);
    { int n; n = 1; { int n; n = 2; } }
    nueve(1, 2, 3, 4, 5, 6, 7, 8, n);
}
