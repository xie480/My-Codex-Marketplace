import java.util.*;
/** ACM 参考实现：求树中最长简单路径包含的边数。 */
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

  /** 二叉树结点。 */
  static class Node {
    int v;
    Node l, r;

  /** 以 x 初始化结点。 */
    Node(int x) {
      v = x;
    }
  }

  /** 按非空父结点的顺序分配孩子并返回根。 */
  static Node tree() {
    int n = I();
    if (n == 0)
      return null;
    Node root = new Node(I());
    var q = new ArrayDeque<Node>();
    q.add(root);
    while (n > 1) {
      Node t = q.remove();
      for (int k = 0; k < 2 && n > 1; k++) {
        n--;
        String s = in.next();
        if (s.equals("null"))
          continue;
        Node c = new Node(Integer.parseInt(s));
        q.add(c);
        if (k == 0)
          t.l = c;
        else
          t.r = c;
      }
    }
    return root;
  }
  static int best;

  /** 递归处理当前子问题及其边界。求树中最长简单路径包含的边数。 */
  static int depth(Node t) {
    if (t == null)
      return 0;
    int l = depth(t.l), r = depth(t.r);
    best = Math.max(best, l + r);
    return 1 + Math.max(l, r);
  }

  /** 从标准输入求解并打印结果，不读取命令行参数。 */
  public static void main(String[] args) {
    Node root = tree();
    depth(root);
    p(best);
  }
}