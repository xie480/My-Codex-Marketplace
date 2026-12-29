import java.util.*;
/** ACM 参考实现：将次数后方括号内的内容重复展开，支持嵌套。 */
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
    var q = new ArrayDeque<StringBuilder>();
    var times = new ArrayDeque<Integer>();
    StringBuilder b = new StringBuilder();
    int k = 0;
    for (char c : s.toCharArray()) {
      if (Character.isDigit(c))
        k = k * 10 + c - '0';
      else if (c == '[') {
        q.push(b);
        times.push(k);
        k = 0;
        b = new StringBuilder();
      } else if (c == ']')
        b = q.pop().append(b.toString().repeat(times.pop()));
      else
        b.append(c);
    }
    p(b);
  }
}