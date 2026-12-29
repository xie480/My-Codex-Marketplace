import java.util.*;
/** ACM 参考实现：每项代表向右最大步数，保证可达，求到末端最少跳数。 */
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
    int n = I();
    int[] a = arr(n);
    int far = 0, end = 0, b = 0;
    for (int i = 0; i < n - 1; i++) {
      far = Math.max(far, i + a[i]);
      if (i == end) {
        end = far;
        b++;
      }
    }
    p(b);
  }
}