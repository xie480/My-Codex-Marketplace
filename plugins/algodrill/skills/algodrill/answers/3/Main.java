import java.util.*;
/** ACM 参考实现：求不含重复字符的最长连续片段长度。 */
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
    int[] last = new int[65536];
    int l = 0, r = 0;
    for (int i = 0; i < n; i++) {
      char c = s.charAt(i);
      l = Math.max(l, last[c]);
      r = Math.max(r, i - l + 1);
      last[c] = i + 1;
    }
    p(r);
  }
}