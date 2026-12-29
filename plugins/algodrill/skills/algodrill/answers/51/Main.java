import java.util.*;
/** ACM 参考实现：在 n 阶棋盘放 n 个皇后，任意两个不得同行、同列或同斜线，列出所有布局。 */
public class Main {
  static Scanner in = new Scanner(System.in);

  /** 读下一个整数。 */
  static int I() {
    return in.nextInt();
  }

  /** 输出一行结果 x。 */
  static void p(Object x) {
    System.out.println(x);
  }

  /** 输出以空格分隔的元素 x。 */
  static void o(Object x) {
    System.out.print(x + " ");
  }

  /**
       递归处理当前子问题及其边界。在 n 阶棋盘放 n
       个皇后，任意两个不得同行、同列或同斜线，列出所有布局。
     */
  static void go(int[] a, int i, String s) {
    int n = a.length;
    if (i == n)
      p(s.trim());
  outer:
    for (int j = 0; j < n; j++) {
      for (int h = 0; h < i; h++)
        if (a[h] == j || Math.abs(a[h] - j) == i - h)
          continue outer;
      a[i] = j;
      go(a, i + 1,
          s + " "
              + ".".repeat(j) + "Q"
              + ".".repeat(n - j - 1));
    }
  }

  /** 从标准输入求解并打印结果，不读取命令行参数。 */
  public static void main(String[] args) {
    go(new int[I()], 0, "");
  }
}