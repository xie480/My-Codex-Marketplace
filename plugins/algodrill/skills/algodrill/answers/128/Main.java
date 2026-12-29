import java.util.*;
/** ACM 参考实现：忽略原顺序和重复项，求最长逐一递增整数段长度。 */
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
    var h = new HashSet<Integer>();
    for (int x : a) h.add(x);
    int b = 0;
    for (int x : h)
      if (!h.contains(x - 1)) {
        int y = x;
        while (h.contains(y)) y++;
        b = Math.max(b, y - x);
      }
    p(b);
  }
}