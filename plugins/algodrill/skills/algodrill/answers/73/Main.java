import java.util.*;
/** ACM 参考实现：把原矩阵中含零的行和列全部清零。 */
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

  /** 按输入次序输出数组 a。 */
  static void show(int[] a) {
    for (int x : a) o(x);
    p("");
  }

  /** 从标准输入求解并打印结果，不读取命令行参数。 */
  public static void main(String[] args) {
    int n = I(), m = I();
    int[][] a = new int[n][];
    for (int i = 0; i < n; i++) a[i] = arr(m);
    boolean[] x = new boolean[n], y = new boolean[m];
    for (int i = 0; i < n; i++)
      for (int j = 0; j < m; j++)
        if (a[i][j] == 0)
          x[i] = y[j] = true;
    for (int i = 0; i < n; i++) {
      for (int j = 0; j < m; j++)
        if (x[i] || y[j])
          a[i][j] = 0;
      show(a[i]);
    }
  }
}