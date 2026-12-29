import java.util.*;
/** ACM 参考实现：打印前 n 行，每行两端为 1，中间等于上一行相邻两项之和。 */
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
    int n = I();
    long[] a = new long[n + 1];
    a[0] = 1;
    for (int i = 0; i < n; i++) {
      for (int j = i; j > 0; j--) a[j] += a[j - 1];
      for (int j = 0; j <= i; j++) o(a[j]);
      p("");
    }
  }
}