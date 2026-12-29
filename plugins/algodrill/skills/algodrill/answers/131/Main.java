import java.util.*;
/** ACM 参考实现：在字符之间切分，使每段都回文，列出全部方案。 */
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

  /** 递归处理当前子问题及其边界。在字符之间切分，使每段都回文，列出全部方案。 */
  static void go(String s, String path) {
    if (s.isEmpty())
      p(path.trim());
    for (int i = 1; i <= s.length(); i++) {
      String t = s.substring(0, i);
      if (t.equals(new StringBuilder(t).reverse().toString()))
        go(s.substring(i), path + " " + t);
    }
  }

  /** 从标准输入求解并打印结果，不读取命令行参数。 */
  public static void main(String[] args) {
    String s = in.nextLine();
    int n = s.length();
    go(s, "");
  }
}