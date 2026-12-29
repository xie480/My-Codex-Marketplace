import java.util.*;
/** ACM 参考实现：从任意格出发沿上下左右拼出指定词，每格最多使用一次。 */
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

  /** 递归处理当前子问题及其边界。从任意格出发沿上下左右拼出指定词，每格最多使用一次。 */
  static boolean go(char[][] a, int i, int j, String s, int k) {
    if (k == s.length())
      return true;
    if (i < 0 || i >= a.length || j < 0 || j >= a[0].length || a[i][j] != s.charAt(k))
      return false;
    a[i][j] = 0;
    boolean b = go(a, i + 1, j, s, k + 1) || go(a, i - 1, j, s, k + 1) || go(a, i, j + 1, s, k + 1)
        || go(a, i, j - 1, s, k + 1);
    a[i][j] = s.charAt(k);
    return b;
  }

  /** 从标准输入求解并打印结果，不读取命令行参数。 */
  public static void main(String[] args) {
    int n = I(), m = I();
    char[][] a = new char[n][];
    for (int i = 0; i < n; i++) a[i] = in.next().toCharArray();
    String s = in.next();
    for (int i = 0; i < n; i++)
      for (int j = 0; j < m; j++)
        if (go(a, i, j, s, 0)) {
          p(true);
          return;
        }
    p(false);
  }
}