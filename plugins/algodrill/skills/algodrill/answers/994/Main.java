import java.util.*;
/** ACM 参考实现：每分钟腐烂格会感染上下左右的新鲜格，求全部腐烂的最短时间，不可能则为 -1。 */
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
    int n = I(), m = I();
    int[][] a = new int[n][];
    for (int i = 0; i < n; i++) a[i] = arr(m);
    var q = new ArrayDeque<Integer>();
    int fresh = 0, b = 0;
    for (int i = 0; i < n; i++)
      for (int j = 0; j < m; j++) {
        if (a[i][j] == 2)
          q.add(i * m + j);
        if (a[i][j] == 1)
          fresh++;
      }
    while (fresh > 0 && !q.isEmpty()) {
      b++;
      for (int k = q.size(); k > 0; k--) {
        int x = q.remove();
        for (int[] d : new int[][] {{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) {
          int i = x / m + d[0], j = x % m + d[1];
          if (i >= 0 && i < n && j >= 0 && j < m && a[i][j] == 1) {
            a[i][j] = 2;
            fresh--;
            q.add(i * m + j);
          }
        }
      }
    }
    p(fresh > 0 ? -1 : b);
  }
}