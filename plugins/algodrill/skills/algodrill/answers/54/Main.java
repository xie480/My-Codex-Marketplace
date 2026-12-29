import java.util.*;
/** ACM 参考实现：从左上角向右出发，按顺时针螺旋次序访问全部元素。 */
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
    int l = 0, r = m - 1, u = 0, d = n - 1;
    while (l <= r && u <= d) {
      for (int j = l; j <= r; j++) o(a[u][j]);
      u++;
      for (int i = u; i <= d; i++) o(a[i][r]);
      r--;
      if (u <= d)
        for (int j = r; j >= l; j--) o(a[d][j]);
      d--;
      if (l <= r)
        for (int i = d; i >= u; i--) o(a[i][l]);
      l++;
    }
  }
}