import java.util.*;
/** ACM 参考实现：输出任意一个最长的连续回文片段。 */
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
    String best = "";
    for (int i = 0; i < 2 * n; i++) {
      int l = i / 2, r = (i + 1) / 2;
      while (l >= 0 && r < n && s.charAt(l) == s.charAt(r)) {
        l--;
        r++;
      }
      if (r - l - 1 > best.length())
        best = s.substring(l + 1, r);
    }
    p(best);
  }
}