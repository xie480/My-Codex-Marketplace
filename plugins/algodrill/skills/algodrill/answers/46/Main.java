import java.util.*;
/** ACM 参考实现：列举互异整数的全部排列。 */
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

  /** 按输入次序输出数组 a。 */
  static void show(int[] a) {
    for (int x : a) o(x);
    p("");
  }

  /** 递归处理当前子问题及其边界。列举互异整数的全部排列。 */
  static void go(int[] a, int i) {
    if (i == a.length)
      show(a);
    for (int j = i; j < a.length; j++) {
      int x = a[i];
      a[i] = a[j];
      a[j] = x;
      go(a, i + 1);
      a[j] = a[i];
      a[i] = x;
    }
  }

  /** 从标准输入求解并打印结果，不读取命令行参数。 */
  public static void main(String[] args) {
    int n = I();
    int[] a = arr(n);
    go(a, 0);
  }
}