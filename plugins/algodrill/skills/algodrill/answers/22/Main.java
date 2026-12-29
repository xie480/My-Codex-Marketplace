import java.util.*;
/** ACM 参考实现：列出由 n 对圆括号组成的所有合法串。 */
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

  /** 递归处理当前子问题及其边界。列出由 n 对圆括号组成的所有合法串。 */
  static void go(String s, int left, int open) {
    if (left + open == 0)
      p(s);
    if (left > 0)
      go(s + "(", left - 1, open + 1);
    if (open > 0)
      go(s + ")", left, open - 1);
  }

  /** 从标准输入求解并打印结果，不读取命令行参数。 */
  public static void main(String[] args) {
    go("", I(), 0);
  }
}