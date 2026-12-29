import java.util.*;
/** ACM 参考实现：求只含圆括号的字符串中最长合法连续段长度。 */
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
    var q = new ArrayDeque<Integer>();
    q.push(-1);
    int b = 0;
    for (int i = 0; i < n; i++) {
      if (s.charAt(i) == '(')
        q.push(i);
      else {
        q.pop();
        if (q.isEmpty())
          q.push(i);
        else
          b = Math.max(b, i - q.peek());
      }
    }
    p(b);
  }
}