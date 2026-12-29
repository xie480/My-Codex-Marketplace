import java.util.*;
/** ACM 参考实现：对每一天求到下一个更热日子的间隔，若没有则填零。 */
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

  /** 从标准输入求解并打印结果，不读取命令行参数。 */
  public static void main(String[] args) {
    int n = I();
    int[] a = arr(n);
    var q = new ArrayDeque<Integer>();
    int[] b = new int[n];
    for (int i = 0; i < n; i++) {
      while (!q.isEmpty() && a[q.peek()] < a[i]) {
        int j = q.pop();
        b[j] = i - j;
      }
      q.push(i);
    }
    show(b);
  }
}