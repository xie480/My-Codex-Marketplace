import java.util.*;
/** ACM 参考实现：词典中的词可重复使用，判断能否将原串完整切词。 */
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

  /** 从标准输入求解并打印结果，不读取命令行参数。 */
  public static void main(String[] args) {
    String s = in.nextLine();
    int n = s.length();
    int m = I();
    String[] w = new String[m];
    for (int i = 0; i < m; i++) w[i] = in.next();
    boolean[] d = new boolean[n + 1];
    d[0] = true;
    for (int i = 0; i < n; i++)
      if (d[i])
        for (String t : w)
          if (s.startsWith(t, i))
            d[i + t.length()] = true;
    p(d[n]);
  }
}