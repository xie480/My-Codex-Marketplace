import java.util.*;
/** ACM 参考实现：模拟栈并在查询时返回当前栈顶或最小值。 */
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
    var q = new ArrayDeque<Integer>();
    var h = new ArrayDeque<Integer>();
    for (int i = I(); i > 0; i--) {
      switch (in.next()) {
        case "push" -> {
          int x = I();
          q.push(x);
          h.push(h.isEmpty() ? x : Math.min(h.peek(), x));
        }
        case "pop" -> {
          q.pop();
          h.pop();
        }
        case "top" -> p(q.peek());
        default -> p(h.peek());
      }
    }
  }
}