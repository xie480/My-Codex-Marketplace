import java.util.*;
/** ACM 参考实现：统计由上下左右相连的 1 组成的连通块数。 */
public class Main {
  static Scanner in = new Scanner(System.in);

  /** 读下一个整数。 */
  static int I() {
    return in.nextInt();
  }

  /** 输出一行结果 x。 */
  static void p(Object x) {
    System.out.println(x);
  }

  /** 输出以空格分隔的元素 x。 */
  static void o(Object x) {
    System.out.print(x + " ");
  }

  /** 从标准输入求解并打印结果，不读取命令行参数。 */
  public static void main(String[] args) {
    int n = I(), m = I();
    char[][] a = new char[n][];
    for (int i = 0; i < n; i++) a[i] = in.next().toCharArray();
    int b = 0;
    for (int i = 0; i < n; i++)
      for (int j = 0; j < m; j++)
        if (a[i][j] == '1') {
          b++;
          var q = new ArrayDeque<Integer>();
          q.add(i * m + j);
          while (!q.isEmpty()) {
            int x = q.remove(), u = x / m, v = x % m;
            if (a[u][v] != '1')
              continue;
            a[u][v] = '0';
            if (u > 0)
              q.add(x - m);
            if (u + 1 < n)
              q.add(x + m);
            if (v > 0)
              q.add(x - 1);
            if (v + 1 < m)
              q.add(x + 1);
          }
        }
    p(b);
  }
}