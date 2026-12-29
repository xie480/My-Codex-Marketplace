import java.util.*;
/** ACM 参考实现：每对课程中前者依赖后者，判断是否存在修完所有课的次序。 */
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
    int n = I(), m = I();
    var g = new ArrayList<List<Integer>>();
    for (int i = 0; i < n; i++) g.add(new ArrayList<>());
    int[] d = new int[n];
    while (m-- > 0) {
      int x = I(), y = I();
      g.get(y).add(x);
      d[x]++;
    }
    var q = new ArrayDeque<Integer>();
    for (int i = 0; i < n; i++)
      if (d[i] == 0)
        q.add(i);
    while (!q.isEmpty()) {
      n--;
      for (int x : g.get(q.remove()))
        if (--d[x] == 0)
          q.add(x);
    }
    p(n == 0);
  }
}