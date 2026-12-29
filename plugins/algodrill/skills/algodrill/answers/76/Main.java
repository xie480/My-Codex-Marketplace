import java.util.*;
/** ACM 参考实现：在首串中找覆盖第二串全部字符及重复次数的最短片段，无解输出空行。 */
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
    int[] c = new int[65536];
    for (char x : t.toCharArray()) c[x]++;
    int need = t.length(), l = 0, b = n + 1, h = 0;
    for (int i = 0; i < n; i++) {
      if (c[s.charAt(i)]-- > 0)
        need--;
      while (need == 0 && l <= i) {
        if (i - l + 1 < b) {
          b = i - l + 1;
          h = l;
        }
        if (++c[s.charAt(l++)] > 0)
          need++;
      }
    }
    p(b > n ? "" : s.substring(h, h + b));
  }
}