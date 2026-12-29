import java.util.*;
/** ACM 参考实现：每次走一级或两级，求走完楼梯的方式数。 */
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
    long a = 1, b = 1;
    for (int i = I(); i > 0; i--) {
      long c = a + b;
      a = b;
      b = c;
    }
    p(a);
  }
}