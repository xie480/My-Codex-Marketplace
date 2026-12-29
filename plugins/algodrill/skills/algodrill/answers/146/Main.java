import java.util.*;
/** ACM 参考实现：按容量维护键值，访问或更新会刷新使用顺序，满时淘汰最久未使用的键。 */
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
    int k = I();
    var map = new LinkedHashMap<Integer, Integer>(16, 0.75f, true);
    for (int i = I(); i > 0; i--) {
      String op = in.next();
      int x = I();
      if (op.equals("get"))
        p(map.getOrDefault(x, -1));
      else {
        map.put(x, I());
        if (map.size() > k)
          map.remove(map.keySet().iterator().next());
      }
    }
  }
}