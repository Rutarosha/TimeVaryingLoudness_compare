// 通用样式函数。blackboard保留黑板粗体入口：双写模块中的bb会覆盖Typst的bb函数。
#let up = math.upright
#let bd = math.bold
#let bu(body) = math.upright(math.bold(body))
#let blackboard = math.bb
