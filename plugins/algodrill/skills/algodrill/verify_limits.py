"""本机真实 JDK 资源验收，所有程序均为本仓自制。"""

from judge import judge

PROGRAMS = {
    "CE": "int x=;",
    "TLE": "while(true){}",
    "MLE": "byte[] a=new byte[200000000];",
    "OLE": 'while(true)System.out.println("x".repeat(1000));',
    "RE": "throw new RuntimeException();",
    "OK": 'try {new ProcessBuilder(System.getenv("SystemRoot")+"\\\\System32\\\\whoami.exe").start();throw new RuntimeException("unexpected child");} catch(java.io.IOException e){System.out.println("blocked");}',
}

if __name__ == "__main__":
    try:
        judge("invalid", [])
        raise AssertionError("未授权执行")
    except PermissionError:
        pass
    for verdict, body in PROGRAMS.items():
        code = (
            "public class Main { public static void main(String[] args){" + body + "} }"
        )
        r = judge(code, [dict(input="")], trusted=True)
        print(
            verdict, r["verdict"], r["ms"], r["mib"], r["stdout"][:10], r["stderr"][:90]
        )
        assert r["verdict"] == verdict
        if verdict == "OK":
            assert r["stdout"].strip() == "blocked"
