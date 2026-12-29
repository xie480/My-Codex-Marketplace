import java.util.*;
/** ACM 参考实现：返回出现次数最高的 k 个不同值，频次相同时允许任选。 */
public class Main {
  static Scanner in = new Scanner(System.in);

  /** 读下一个整数。 */
  static int I() {
    return in.nextInt();
  }

  /** 读入 n 个整数并返回。 */
  static int[] arr(int n) {
    int[] a = new int[n];
    for (int i = 0; i < n; i++) a[i] = I();
    return a;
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
    int n = I(), k = I();
    int[] a = arr(n);
    var h = new HashMap<Integer, Integer>();
    for (int x : a) h.merge(x, 1, Integer::sum);
    var b = new ArrayList<>(h.keySet());
    b.sort(Comparator.comparingInt(x -> - h.get(x)));
    for (int i = 0; i < k; i++) o(b.get(i));
  }
}