import java.util.*;
/** ACM 参考实现：检查三类括号是否按类型正确嵌套并全部配对。 */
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
    for (char c : s.toCharArray()) {
      int i = "()[]{}".indexOf(c);
      if (i % 2 == 0)
        q.push(i + 1);
      else if (q.isEmpty() || q.pop() != i) {
        p(false);
        return;
      }
    }
    p(q.isEmpty());
  }
}