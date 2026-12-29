import java.util.*;
/** ACM 参考实现：依次添加整数，查询时输出截至当前的中位数。 */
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
    var l = new PriorityQueue<Integer>(Comparator.reverseOrder());
    var r = new PriorityQueue<Integer>();
    for (int i = I(); i > 0; i--) {
      if (in.next().equals("addNum")) {
        l.add(I());
        r.add(l.remove());
        if (r.size() > l.size())
          l.add(r.remove());
      } else
        p(l.size() > r.size() ? l.peek() : ((long) l.peek() + r.peek()) / 2.0);
    }
  }
}