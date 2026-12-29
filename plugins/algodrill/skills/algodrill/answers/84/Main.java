import java.util.*;
/** ACM 参考实现：求直方图中底边水平的最大内接矩形面积。 */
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
    var q = new ArrayDeque<Integer>();
    int best = 0;
    for (int i = 0; i <= n; i++) {
      while (!q.isEmpty() && (i == n || a[q.peek()] > a[i])) {
        int h = a[q.pop()];
        best = Math.max(best, h * (i - (q.isEmpty() ? -1 : q.peek()) - 1));
      }
      q.push(i);
    }
    p(best);
  }
}