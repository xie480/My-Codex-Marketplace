import java.util.*;
/** ACM 参考实现：列出首串中与第二串字符频次相同的连续段起点。 */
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
    int[] c = new int[26];
    for (char x : t.toCharArray()) c[x - 'a']++;
    for (int i = 0; i < n; i++) {
      c[s.charAt(i) - 'a']--;
      if (i >= t.length())
        c[s.charAt(i - t.length()) - 'a']++;
      if (Arrays.equals(c, new int[26]))
        o(i + 1 - t.length());
    }
  }
}