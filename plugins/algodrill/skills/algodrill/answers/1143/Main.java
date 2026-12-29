import java.util.*;
/** ACM 参考实现：求两串最长公共子序列长度，可跳过字符但不能调换顺序。 */
public class Main {
  static Scanner in = new Scanner(System.in);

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
    String s = in.nextLine();
    int n = s.length();
    String t = in.nextLine();
    int m = t.length();
    int[][] d = new int[n + 1][m + 1];
    for (int i = 1; i <= n; i++)
      for (int j = 1; j <= m; j++)
        d[i][j] = s.charAt(i - 1) == t.charAt(j - 1) ? 1 + d[i - 1][j - 1]
                                                     : Math.max(d[i - 1][j], d[i][j - 1]);
    p(d[n][m]);
  }
}