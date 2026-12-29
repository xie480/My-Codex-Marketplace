import java.util.*;
/** ACM 参考实现：把每一位 2 至 9 替换为电话键盘对应的一个字母，列出所有结果。 */
public class Main {
  static Scanner in = new Scanner(System.in);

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
    String s = in.nextLine();
    int n = s.length();
    List<String> q = List.of("");
    for (char c : s.toCharArray()) {
      var next = new ArrayList<String>();
      for (String w : q)
        for (char x : "abc def ghi jkl mno pqrs tuv wxyz".split(" ")[c - '2'].toCharArray())
          next.add(w + x);
      q = next;
    }
    if (n > 0)
      q.forEach(System.out::println);
  }
}