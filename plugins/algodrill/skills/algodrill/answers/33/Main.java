import java.util.*;
/** ACM 参考实现：严格递增数组经循环平移，定位目标下标，未找到返回 -1。 */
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
    int t = I(), l = 0, r = n - 1;
    while (l <= r) {
      int m = (l + r) / 2;
      if (a[m] == t) {
        p(m);
        return;
      }
      if (a[l] <= a[m] ? a[l] <= t && t < a[m] : !(a[m] < t && t <= a[r]))
        r = m - 1;
      else
        l = m + 1;
    }
    p(-1);
  }
}