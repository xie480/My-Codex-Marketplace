import java.util.*;
/** ACM 参考实现：找出来自不同位置、和为零的所有不重复数值三元组。 */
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
    int n = I();
    int[] a = arr(n);
    Arrays.sort(a);
    for (int i = 0; i < n; i++) {
      if (i > 0 && a[i] == a[i - 1])
        continue;
      int l = i + 1, r = n - 1;
      while (l < r) {
        long v = (long) a[i] + a[l] + a[r];
        if (v == 0) {
          p(a[i] + " " + a[l] + " " + a[r]);
          int x = a[l];
          while (l < r && a[l] == x) l++;
        } else if (v < 0)
          l++;
        else
          r--;
      }
    }
  }
}