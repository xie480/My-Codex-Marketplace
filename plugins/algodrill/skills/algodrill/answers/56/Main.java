import java.util.*;
/** ACM 参考实现：重叠或端点相接的闭区间合并，按左端点输出。 */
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
    int[][] a = new int[n][];
    for (int i = 0; i < n; i++) a[i] = arr(2);
    Arrays.sort(a, Comparator.comparingInt(x -> x[0]));
    for (int i = 0; i < n;) {
      int l = a[i][0], r = a[i++][1];
      while (i < n && a[i][0] <= r) r = Math.max(r, a[i++][1]);
      p(l + " " + r);
    }
  }
}