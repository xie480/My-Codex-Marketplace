import java.util.*;
/** ACM 参考实现：将字符串切成尽量多段，每种字符只能出现在一段内，输出各段长度。 */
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
    for (int i = 0; i < n; i++) last[s.charAt(i)] = i;
    int l = 0, r = 0;
    for (int i = 0; i < n; i++) {
      r = Math.max(r, last[s.charAt(i)]);
      if (i == r) {
        o(i - l + 1);
        l = i + 1;
      }
    }
  }
}