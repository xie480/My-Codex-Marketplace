import java.util.*;
/** ACM 参考实现：将严格升序数组构造成每个结点左右高度差至多一的搜索树。 */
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

  /** 二叉树结点。 */
  static class Node {
    int v;
    Node l, r;

  /** 以 x 初始化结点。 */
    Node(int x) {
      v = x;
    }
  }

  /** 层序输出根为 t 的树，略去末尾空指针。 */
  static void printTree(Node t) {
    List<Node> q = new ArrayList<>();
    q.add(t);
    for (int i = 0; i < q.size(); i++) {
      Node u = q.get(i);
      if (u != null) {
        q.add(u.l);
        q.add(u.r);
      }
    }
    while (!q.isEmpty() && q.get(q.size() - 1) == null) q.remove(q.size() - 1);
    for (Node u : q) o(u == null ? "null" : u.v);
  }

  /** 递归处理当前子问题及其边界。将严格升序数组构造成每个结点左右高度差至多一的搜索树。 */
  static Node build(int[] a, int l, int r) {
    if (l >= r)
      return null;
    int m = (l + r) / 2;
    Node t = new Node(a[m]);
    t.l = build(a, l, m);
    t.r = build(a, m + 1, r);
    return t;
  }

  /** 从标准输入求解并打印结果，不读取命令行参数。 */
  public static void main(String[] args) {
    int n = I();
    int[] a = arr(n);
    printTree(build(a, 0, n));
  }
}