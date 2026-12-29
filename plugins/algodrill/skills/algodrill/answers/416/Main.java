import java.util.*;
/** ACM 参考实现：判断正整数序列能否分为元素和相同的两部分。 */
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
    int s = Arrays.stream(a).sum();
    boolean[] d = new boolean[s + 1];
    d[0] = true;
    for (int x : a)
      for (int i = s; i >= x; i--) d[i] |= d[i - x];
    p(s % 2 == 0 && d[s / 2]);
  }
}