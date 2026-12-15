// ============================================================
// 课程小作业模板
// 用法：#show: homework.with(...) —— 参数与说明见 README.md
// ============================================================

// ---------- 字体方案 ----------
// 注意：Typst 按字体内部的家族名（name table）识别字体，与 Windows 的显示名不一定相同。用 `typst fonts --variants` 查到的名字才是栈里该写的名字。
#let font-schemes = (
  // 无衬线（默认）
  sans: (
    "Helvetica Now Text",
    "MiSans",
  ),
  // 衬线
  serif: (
    "New Computer Modern",
    "Source Han Serif SC",
  ),
)
// 等宽
#let mono-fonts = ("Maple Mono NF",)

// ---------- QOTS 字号阶梯 ----------
// 0 号 = 1cm；标准步长为 0.25，允许连续插值；正文默认 -1.25 号。
#let qots(n: -1.25) = calc.pow(2.0, n) * 1cm

// ---------- 三线表 ----------
// 用法：academic-table(columns: 3, header: ([列1], [列2], [列3]), [行1列1], ...)
// - 默认字号为 -1.5 号（与题注同级，比正文小 0.25 号），启用等宽数字 tnum；
// - 表内关闭首行缩进与两端对齐，收紧行距，避免多行文本单元格继承正文段落样式；
// - header 为顶行表头（加粗 + 0.2mm 栏目线 + 跨页重复）；
// - row-header: true 开启第一列表头（第 0 列加粗；与 header 同用时左上角不会双重加粗）；
// - 其余命名参数（如 fill、rows、gutter 等）透传给原生 table，位置参数可直接混写 table.hline / table.vline / table.cell。
#let academic-table(
  columns: auto,
  header: (),
  row-header: false,
  align: center + horizon,
  inset: (x: 2.5mm, y: 1.8mm),
  size: qots(n: -1.5),
  stroke: none,
  ..args,
) = {
  let has-header = header.len() > 0
  let head = if has-header {
    (table.header(..header), table.hline(stroke: 0.2mm))
  } else {
    ()
  }
  set text(size: size, features: ("tnum",))
  set par(first-line-indent: 0em, justify: false, leading: 0.65em)
  show table.cell: it => {
    if (has-header and it.y == 0) or (row-header and it.x == 0 and it.colspan == 1) {
      set text(weight: "bold")
      it
    } else {
      it
    }
  }
  table(
    columns: columns,
    align: align,
    stroke: stroke,
    inset: inset,
    ..args.named(),
    table.hline(stroke: 0.4mm),
    ..head,
    ..args.pos(),
    table.hline(stroke: 0.4mm),
  )
}

// ---------- 模板主体 ----------
#let homework(
  course: "",              // 课程名称
  title: "作业",           // 作业标题，如 "第3次作业"
  class: "",               // 班级
  name: "",                // 姓名
  id: "",                  // 学号
  date: datetime.today(),  // 日期；也可直接传字符串
  scheme: "sans",          // 字体方案："sans"（默认）或 "serif"
  title-step: -0.5,        // 页首大标题的号数
  info-spacing: 1em,       // 页首信息行中 班级/姓名/学号/日期 各项之间的间距
  eq-numbering: none,      // 公式编号：默认不编号
  body,
) = {
  let text-fonts = font-schemes.at(scheme)

  // ---- 字号：统一使用 QOTS；正文默认为 -1.25 号 ----
  let body-size = qots()       // 正文：≈12pt（小四）
  let h1-size = qots(n: -0.5)  // 一级标题
  let h2-size = qots(n: -0.75) // 二级标题
  let h3-size = qots(n: -1)    // 三级标题
  let h4-size = qots(n: -1.25) // 四级标题
  let small-size = qots(n: -1.5) // 代码块、题注：≈10pt（正文 −0.25 号）
  let title-size = qots(n: title-step) // 页首大标题

  // ---- 页面：A4，页脚居中页码 "1 / N" ----
  set page(
    paper: "a4",
    margin: (x: 2.5cm, y: 2.6cm),
    numbering: "1 / 1",
  )

  // ---- 正文文字：两端对齐，约 1.5 倍行距，首行缩进两字符 ----
  set text(font: text-fonts, size: body-size, lang: "zh")
  set par(
    justify: true,
    leading: 0.8em,
    spacing: 1.2em,
    first-line-indent: (amount: 2em, all: true),
  )

  // ---- 列表：锁定标记盒宽，一切位置落在 1em 网格上，与字体方案无关 ----
  // 机制：Typst 把每个条目排成 [indent][标记盒][body-indent][正文]，嵌套列表的
  //   indent 相对「外层条目正文的左缘」起算，故 层间步进 = 标记盒宽 + body-indent + indent。
  //   标记盒宽本是「该列表最宽编号/符号的占位宽度」（字体度量，换字体即漂）；
  //   这里把编号与符号统一包进宽度固定的盒子（盒内右对齐），盒宽从此是常量——
  //   measure 验证盒子按声明宽度计入标记区——步进公式中不再含任何字体度量，
  //   有序/无序/混合嵌套全部落在同一网格上，换 sans/serif 方案位置逐像素一致。
  // 三个常数即维护接口，改动时保持两条不变式（单位 em）：
  //   顶层锚点 = list-top-pad + list-indent = 2        （与段落首行缩进对齐）
  //   层间步进 = list-marker-width + 0.5 + list-indent = 2   （0.5 为 body-indent 默认值）
  // 现值 pad 2 / indent 0 / 盒宽 1.5 → 标记盒在 2/4/6/…em，正文在 4/6/8/…em。
  // 编号右对齐于盒右缘：超宽编号（如两位数 "12."）向左探入空白的缩进区，
  //   无碰撞，小数点与各条正文仍对齐（Word 同款）；三位数编号会明显左探，不建议。
  // 想改浅就把三者按不变式联动改，例如「1em 网格」：pad 1 / indent 0 / 盒宽 0.5
  //   （编号右缘在 1.5/2.5/…em，正文在 2/3/4/…em；代价：两位数编号会探出页边距）。
  let list-marker-width = 1.5em
  let list-indent = 0em
  let list-top-pad = 2em
  set enum(
    indent: list-indent,
    // 包盒子为锁宽；tnum 仅作用于编号（不用 show-set 是因为会波及条目正文里的数字）
    numbering: (..nums) => box(width: list-marker-width, align(end)[
      #text(features: ("tnum",))[#numbering("1.", ..nums)]
    ]),
  )
  // marker 保留 Typst 默认的分层轮换（• / ‣ / –），仅逐个锁宽
  set list(
    indent: list-indent,
    marker: ([•], [‣], [–]).map(m => box(width: list-marker-width, align(end)[#m])),
  )
  // 顶层列表整体右垫 list-top-pad：pad 是包装而非元素自身参数，故能按层生效
  // （show 规则内部的 set 不作用于被 show 的元素自身；show enum.item 会把
  // 枚举拆成单条列表、编号全变回 1——两条路都走不通，故用状态机识别顶层）
  let list-depth = state("homework-list-depth", 0)
  show enum: it => {
    let top = list-depth.at(here()) == 0
    list-depth.update(d => d + 1)
    if top { pad(left: list-top-pad, it) } else { it }
    list-depth.update(d => d - 1)
  }
  show list: it => {
    let top = list-depth.at(here()) == 0
    list-depth.update(d => d + 1)
    if top { pad(left: list-top-pad, it) } else { it }
    list-depth.update(d => d - 1)
  }

  // ---- 标题：自动编号 1 / 1.1 / 1.1.1，字号取阶梯上的绝对长度 ----
  // 注意：必须保持 set 规则写法。若写成 text(size: ..em, it) 那样包裹标题元素，标题自带的分级缩放（一级 ×1.4、二级 ×1.2）会与 em 再乘一遍。
  set heading(numbering: "1.1")
  show heading: set block(above: 1.5em, below: 0.9em)
  show heading.where(level: 1): set text(size: h1-size, weight: "bold")
  show heading.where(level: 2): set text(size: h2-size, weight: "bold")
  show heading.where(level: 3): set text(size: h3-size, weight: "bold")

  // ---- 数学公式：默认不编号。想给某个公式编号并引用时，用局部 set 规则包一层：
  //   #[
  //     #set math.equation(numbering: "(1)")
  //     $ ... $ <eq:xx>
  //   ]
  set math.equation(numbering: eq-numbering)
  // 行内公式两侧各垫 0.25em 弱间距：Typst 的 CJK-西文自动间距（实测恰为 0.25em）
  // 只作用于纯文本字符之间，跨行内元素的边界不生效（typst#2703），补上后与
  // 纯文本的自动间距等宽，「已知$x_n$收敛」这类写法无需再手动加空格。
  // 弱间距遇手动空格会坍缩，残留旧习惯的空格也不会叠出双倍空隙。
  // 已知副作用：公式紧邻标点时标点前也会多出 0.25em（如 "$x$，"）；
  // 条目/段落以公式开头时前侧空隙偶尔不坍缩（typst#8505）。
  show math.equation.where(block: false): it => h(0.25em, weak: true) + it + h(0.25em, weak: true)
  // 引用公式时显示带括号的 "(1)" 而不是默认的 "式 1"；正文里写 "式@eq:xxx"（"(" 是标点，按惯例两侧本就不留空隙）
  // 注意守卫 el.numbering != none：未编号的公式不能引用（Typst 本身就不支持），且 numbering() 收到 none 会直接报错
  show ref: it => {
    let el = it.element
    if el != none and el.func() == math.equation and el.numbering != none and it.supplement == auto {
      link(
        el.location(),
        numbering(el.numbering, ..counter(math.equation).at(el.location())),
      )
    } else {
      it
    }
  }

  // ---- 引用 ----
  // 块引用：灰底、无圆角、左侧长方形竖条；出处右对齐。行内引用保持 Typst 默认。
  // 水平方向用 outset 而非 inset：灰底与竖条向外扩展，引用文字的左缘和缩进均与正文对齐。
  show quote.where(block: true): it => block(
    width: 100%,
    fill: luma(246),
    stroke: (left: 0.9mm + luma(185)),
    inset: (x: 0em, y: 3mm),
    outset: (x: 3.5mm),
    breakable: true,
  )[
    #set par(first-line-indent: (amount: 2em, all: true))
    // 首尾段落边界确保单段引用也触发首行缩进；多段及列表等块级内容的结构不变。
    #parbreak()
    #it.body
    #parbreak()
    #if it.attribution != none [
      #v(0.5em)
      #align(right)[
        #text(size: small-size, fill: luma(70))[— #it.attribution]
      ]
    ]
  ]

  // ---- 代码 ----
  // 行内代码：浅灰底圆角小块，字号与正文一致
  // 两侧各垫 0.25em 弱间距，与行内公式同理（typst#2702），间距留在灰底块之外
  show raw.where(block: false): it => {
    h(0.25em, weak: true)
    box(
      fill: luma(242),
      inset: (x: 1.2mm),
      outset: (y: 0.9mm),
      radius: 1mm,
      text(font: mono-fonts, it),
    )
    h(0.25em, weak: true)
  }
  // 代码块：灰底、无圆角、左侧竖条、带行号、语法高亮
  show raw.where(block: true): it => block(
    width: 100%,
    fill: luma(246),
    stroke: (left: 0.9mm + luma(185)),
    inset: (x: 3.5mm, y: 3mm),
    breakable: true,
  )[
    #set text(font: mono-fonts, size: small-size)
    #set par(leading: 0.8em, justify: false)
    #show raw.line: l => {
      box(width: 1.6em, align(right, text(fill: luma(140))[#l.number]))
      h(0.7em)
      l.body
    }
    #it
  ]

  // ---- 图表：编号 "图 1" / "表 1"，图题在下、表题在上，题注比正文小 0.25 号（small-size）----
  // 题注形如 "图 1 题注内容"：固定补 0.25em 弱间距，确保内容以英文/数字开头时也不粘连；
  // 内容以中文开头时，弱间距与 Typst 的 CJK-西文自动间距坍缩，不会产生双倍空隙。
  set figure(numbering: "1", gap: 0.8em)
  set figure.caption(separator: h(0.25em, weak: true))
  show figure.where(kind: image): set figure(supplement: "图")
  show figure.where(kind: raw): set figure(supplement: "代码")
  show figure.where(kind: table): it => {
    set figure(supplement: "表")
    set figure.caption(position: top)
    it
  }
  show figure.caption: it => text(size: small-size, fill: luma(70), it)

  // ---- 页首信息块：大标题顶头加粗（大于一级标题），班级/姓名/学号/日期一行，间距由 info-spacing 控制 ----
  // 注意：两行之间必须留空行分成两个段落，否则会被排成同一段导致对齐异常
  let date-str = if type(date) == datetime {
    date.display("[year]年[month padding:none]月[day padding:none]日")
  } else {
    date
  }
  block[
    #set par(first-line-indent: 0em)
    #text(size: title-size, weight: "bold")[
      #(course, title).filter(s => s != "").join[ ]
    ]

    #(class, name, id, date-str).filter(s => s != "").join(h(info-spacing))
  ]
  v(0.5em)
  line(length: 100%, stroke: 0.2mm + luma(170))
  v(1.2em, weak: true)

  body
}
