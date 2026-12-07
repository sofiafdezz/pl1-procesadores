/* ERRORES: 10 11 12 13 14 15 16 */
void main(void)
{
    int n; char c; bool b;
    n = 3 < 4;
    n = (n > 1) + (n > 2);
    b = n && !n;
    c = 'a';
    if (c < 'z' || b) output(c);
    b = 1;
    c = 97;
    n = c + 1;
    b = c == 97;
    if (c) output(1);
    n = 2147483648;
    n = -c;
    n = -2147483648;
}
