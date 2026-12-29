import java.util.*;
/** ACM 参考实现：用互异正整数凑目标和，数字可重复，输出所有不同组合。 */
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

  /** 递归处理当前子问题及其边界。用互异正整数凑目标和，数字可重复，输出所有不同组合。 */
  static void go(int[] a, int i, int k, String s) {
    if (k == 0)
      p(s.trim());
    for (int j = i; j < a.length; j++)
      if (a[j] <= k)
        go(a, j, k - a[j], s + " " + a[j]);
  }

  /** 从标准输入求解并打印结果，不读取命令行参数。 */
  public static void main(String[] args) {
    int n = I(), k = I();
    int[] a = arr(n);
    go(a, 0, k, "");
  }
}