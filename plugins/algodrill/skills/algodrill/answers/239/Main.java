import java.util.*;
/** ACM 参考实现：固定长度 k 的窗口向右滑动，依次输出窗口最大值。 */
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
    int n = I(), k = I();
    int[] a = arr(n);
    var q = new ArrayDeque<Integer>();
    for (int i = 0; i < n; i++) {
      if (!q.isEmpty() && q.peek() <= i - k)
        q.remove();
      while (!q.isEmpty() && a[q.getLast()] <= a[i]) q.removeLast();
      q.add(i);
      if (i >= k - 1)
        o(a[q.peek()]);
    }
  }
}