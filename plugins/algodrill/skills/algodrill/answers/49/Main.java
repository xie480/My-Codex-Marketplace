import java.util.*;
/** ACM 参考实现：将字符及其出现次数都相同的单词归为一组。 */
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
    var m = new HashMap<String, List<String>>();
    for (int i = I(); i > 0; i--) {
      String s = in.next();
      char[] a = s.toCharArray();
      Arrays.sort(a);
      m.computeIfAbsent(new String(a), k -> new ArrayList<>()).add(s);
    }
    for (var v : m.values()) p(String.join(" ", v));
  }
}