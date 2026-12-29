import java.util.*;
/** ACM 参考实现：从左上角向右或下走到右下角，最小化沿途格子之和。 */
public class Main {
  static Scanner in = new Scanner(System.in);

  /** 读下一个整数。 */
  static int I() {
    return in.nextInt();
  }

  /** 读入 n 个整数并返回。 */
  static int[] arr(int n) {
    int[] a = new int[n];
    for (int i = 0; i < n; i++) a[i] = I();
    return a;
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
    int[][] a = new int[n][];
    for (int i = 0; i < n; i++) a[i] = arr(m);
    for (int i = 0; i < n; i++)
      for (int j = 0; j < m; j++)
        if (i + j > 0)
          a[i][j] += Math.min(
              i > 0 ? a[i - 1][j] : Integer.MAX_VALUE, j > 0 ? a[i][j - 1] : Integer.MAX_VALUE);
    p(a[n - 1][m - 1]);
  }
}