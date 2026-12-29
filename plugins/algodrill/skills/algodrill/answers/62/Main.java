import java.util.*;
/** ACM 参考实现：从左上角只向右或下走到右下角，求走法数。 */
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
    long[] d = new long[m];
    Arrays.fill(d, 1);
    for (int i = 1; i < n; i++)
      for (int j = 1; j < m; j++) d[j] += d[j - 1];
    p(d[m - 1]);
  }
}