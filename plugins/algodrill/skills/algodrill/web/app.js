"use strict";
// 仅通过唯一 id 操作本页控件。
const $ = (id) => document.getElementById(id);
let [sid, token] = location.hash.slice(1).split(".");
let state,
  task,
  timer,
  dirty = false,
  queue = Promise.resolve(),
  index = 0;
const editor = $("source");

// 串行请求共享草稿，失败时保留当前内容。
async function api(action, data = {}) {
  const response = await fetch("/api", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Session": token },
    body: JSON.stringify({ sid, action, problem: task?.problem, ...data }),
  });
  const value = await response.json();
  if (!response.ok) throw Error(value.error);
  return value;
}
// 将操作排队，避免先前的保存覆盖下一次输入。
function enqueue(fn) {
  queue = queue.then(fn).catch((err) => {
    $("error").textContent = err.message;
    $("error").hidden = false;
    if ($("modal").open) $("modal").close();
    setTimeout(() => {
      $("error").hidden = true;
    }, 6000);
  });
}
// 对齐行号、着色层和输入层。
function scrollCode() {
  $("lines").scrollTop = editor.scrollTop;
  $("colors").scrollTop = editor.scrollTop;
  $("colors").scrollLeft = editor.scrollLeft;
}
// 通过纯文本节点渲染 Java 词法标记，禁止解释用户 HTML。
function paint() {
  const text = editor.value + "\n";
  $("lines").textContent =
    Array.from({ length: text.split("\n").length - 1 }, (_, i) => i + 1).join(
      "\n",
    ) + "\n ";
  const layer = $("colors");
  layer.replaceChildren();
  const re =
    /\/\/[^\n]*|\/\*[\s\S]*?\*\/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b(?:class|public|private|static|void|int|long|double|float|boolean|new|if|else|return|for|while|do|break|continue|try|catch|throws|import|var|final|true|false|null|char|switch|case|default|package|extends)\b|\b\d+\b/g;
  let pos = 0;
  for (const match of text.matchAll(re)) {
    layer.append(text.slice(pos, match.index));
    const span = document.createElement(
      match[0][0] === "/" ? "b" : /^["'\d]/.test(match[0]) ? "u" : "em",
    );
    span.textContent = match[0];
    layer.append(span);
    pos = match.index + match[0].length;
  }
  layer.append(text.slice(pos));
  scrollCode();
}
// 提交修改时携带版本，显式报告多窗口冲突。
async function save() {
  if (!dirty) return;
  const source = editor.value;
  task.rev = await api("save", { rev: task.rev, source });
  task.draft = source;
  dirty = editor.value !== source;
  $("saved").textContent = dirty ? "正在编辑" : "✓ 已保存";
}
// 用户修改后延迟写入，任何代码改动都取消信任勾选。
function edited() {
  paint();
  dirty = true;
  $("trust").checked = false;
  $("saved").textContent = "未保存";
  clearTimeout(timer);
  timer = setTimeout(() => enqueue(save), 400);
}
editor.oninput = edited;
editor.onscroll = scrollCode;
editor.onkeydown = (e) => {
  if (editor.readOnly) return;
  if (e.key === "Tab" && !e.shiftKey) {
    e.preventDefault();
    editor.setRangeText(
      "    ",
      editor.selectionStart,
      editor.selectionEnd,
      "end",
    );
    edited();
  }
};
// 加载选中题目，模拟笔试结束前不展示历史、标签和提示。
function draw(i) {
  index = i;
  task = state.tasks[i];
  for (const id of ["desc", "input", "output", "title"])
    $(id).textContent = task[id];
  $("number").textContent =
    "№ " + task.problem.padStart(4, "0") + "　 /　" + task.difficulty;
  $("mode").textContent =
    (state.interview ? "面试训练 · " + state.minutes + " 分钟" : state.mode) +
    (state.ended ? " · 已交卷" : "");
  $("sampleIn").textContent = $("stdin").value = task.sample.input;
  $("sampleOut").textContent = task.sample.output;
  $("range").textContent =
    task.range + " 每组 3 秒，Java 堆 128 MiB，单流 256 KiB。";
  editor.value = task.draft;
  editor.readOnly = !!state.ended;
  $("trust").checked = $("own").checked = false;
  $("saved").textContent = "✓ 已同步";
  $("stdout").textContent = "stdout";
  $("status").textContent = "等待运行";
  $("hint").textContent = task.hint ? "继续提示" : "请求一级提示";
  $("resource").hidden = $("guide").hidden = $("stderr").hidden = true;
  $("hint").hidden =
    state.mode === "模拟笔试" || state.interview || !!state.ended;
  $("end").hidden = state.mode !== "模拟笔试" || !!state.ended;
  $("stats").hidden = !state.profile;
  $("history").hidden = !state.profile || state.interview;
  $("choose").hidden = state.interview || !state.profile;
  for (const id of ["run", "submit", "sample", "reset"])
    $(id).disabled = !!state.ended;
  $("tabs").replaceChildren();
  if (state.tasks.length > 1)
    state.tasks.forEach((t, j) => {
      const btn = document.createElement("button");
      btn.textContent = "第 " + (j + 1) + " 题";
      btn.disabled = i === j;
      btn.onclick = () =>
        enqueue(async () => {
          await save();
          draw(j);
        });
      $("tabs").append(btn);
    });
  paint();
}
// 从 SQLite 恢复当前会话。
async function load() {
  state = await api("view");
  draw(index);
  if (state.mode === "模拟笔试" && state.ended) recap();
  tick();
}
// 按服务端起始时间计时，笔试到期自动封卷。
function tick() {
  if (!state) return;
  const elapsed = Math.floor(
    (state.ended || Date.now() / 1000) - state.started,
  );
  const remaining = state.minutes * 60 - elapsed;
  const exam = state.mode === "模拟笔试";
  const t = Math.max(0, exam ? remaining : elapsed);
  $("timer").textContent = [
    Math.floor(t / 3600),
    Math.floor(t / 60) % 60,
    t % 60,
  ]
    .map((x) => String(x).padStart(2, "0"))
    .join(":");
  if (exam && !state.ended && remaining <= 0) enqueue(load);
}
setInterval(tick, 1000);
$("reset").onclick = () => {
  if (confirm("将当前草稿恢复为 Java 模板？")) {
    editor.value = state.starter;
    edited();
  }
};
$("hint").onclick = () =>
  enqueue(async () => {
    $("guide").textContent = await api("hint");
    task.hint++;
    $("guide").hidden = false;
    $("hint").textContent = "继续提示";
    $("own").checked = false;
  });
$("end").onclick = () =>
  enqueue(async () => {
    await save();
    state = await api("end");
    draw(index);
    recap();
  });
// 三种运行方式共用编译与判题反馈。
for (const id of ["run", "submit", "sample"])
  $(id).onclick = () =>
    enqueue(async () => {
      if (!$("trust").checked)
        throw Error("请先确认代码可信，本机执行可读写文件和访问网络。");
      for (const key of ["run", "sample", "submit", "reset"])
        $(key).disabled = true;
      editor.readOnly = true;
      $("status").textContent = "编译运行中…";
      try {
        await save();
        const r = await api(id, {
          source: editor.value,
          rev: task.rev,
          stdin: $("stdin").value,
          trusted: true,
          independent: $("own").checked,
        });
        $("status").textContent =
          r.verdict +
          (r.total
            ? "　" +
              r.passed +
              "/" +
              r.total +
              "　" +
              r.ms +
              " ms · " +
              r.mib +
              " MiB"
            : "");
        $("stdout").textContent =
          (r.stdout || "无输出") +
          (r.submission ? "\n提交 " + r.submission : "");
        $("resource").hidden = !r.resources?.length;
        $("measure").textContent = (r.resources || [])
          .map(
            ([ms, mib], i) =>
              "#" + (i + 1) + "  " + ms + " ms · " + mib + " MiB",
          )
          .join("\n");
        $("stderr").hidden = !r.stderr;
        $("stderr").textContent = r.stderr || "";
      } finally {
        for (const key of ["run", "sample", "submit", "reset"])
          $(key).disabled = false;
        editor.readOnly = false;
      }
    });
// 创建模态内容容器，复用原生焦点管理。
function dialog(title) {
  $("heading").textContent = title;
  $("content").replaceChildren();
  $("modal").showModal();
  return $("content");
}
$("close").onclick = () => $("modal").close();
$("choose").onclick = () => {
  const body = dialog("安排训练");
  body.append($("options").content.cloneNode(true));
  body.querySelector("form").onsubmit = (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(e.target));
    enqueue(async () => {
      await save();
      sid = (await api("new", { ...data, minutes: Number(data.minutes) })).sid;
      history.replaceState(null, "", "#" + sid + "." + token);
      index = 0;
      $("modal").close();
      await load();
    });
  };
};
$("stats").onclick = () =>
  enqueue(async () => {
    const p = (await api("view")).profile;
    const body = dialog("能力画像 · " + p.coverage + " / 100");
    for (const [k, v] of Object.entries(p.topics))
      body.append(
        k + "　独立通过 " + v.solo + " / " + v.total + "　" + v.level,
        document.createElement("br"),
      );
    for (const [k, v] of Object.entries(p.problems))
      body.append(
        "#" + k + "　" + v.last + "　错误 " + v.errors + "　复习 " + v.due,
        document.createElement("br"),
      );
  });
$("history").onclick = () =>
  enqueue(async () => {
    const rows = (await api("view")).tasks[index].history;
    const body = dialog("提交记录 · " + rows.length);
    for (const r of rows) {
      const item = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent =
        r.verdict +
        "　" +
        new Date(r.at * 1000).toLocaleString() +
        "　" +
        r.elapsed +
        " 秒";
      const pre = document.createElement("pre");
      pre.textContent =
        r.id +
        "\n" +
        (r.independent ? "独立" : "有辅助") +
        "\n" +
        r.source +
        "\n" +
        (r.notes || "");
      item.append(summary, pre);
      if (!r.notes && r.sid === sid) {
        item.append($("reflection").content.cloneNode(true));
        item.querySelector("form").onsubmit = (e) => {
          e.preventDefault();
          const form = e.target;
          enqueue(async () => {
            await api("review", {
              submission: r.id,
              ...Object.fromEntries(new FormData(form)),
            });
            form.replaceWith("复盘已保存");
          });
        };
      }
      body.append(item);
    }
  });
enqueue(load);

// 笔试封卷后仅汇总本场的最终提交。
function recap() {
  const body = dialog("笔试复盘");
  for (const item of state.tasks) {
    const last = item.history.find((r) => r.sid === sid);
    body.append(
      item.title +
        "　" +
        (last ? last.verdict + " · " + last.elapsed + " 秒" : "未提交"),
      document.createElement("br"),
    );
  }
}
// 在停止本地服务前保存当前草稿，不终止其他工作台。
$("stop").onclick = () =>
  enqueue(async () => {
    if (!confirm("保存草稿并关闭此工作台服务？")) return;
    await save();
    await api("stop");
    document.body.replaceChildren("本地服务已退出。可通过 open 恢复本场训练。");
    state = null;
  });
// 在延迟写入尚未完成时提示用户。
window.addEventListener("beforeunload", (e) => {
  if (dirty) {
    e.preventDefault();
    e.returnValue = true;
  }
});
