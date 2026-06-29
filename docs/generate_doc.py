"""
生成系统功能说明文档 — 量化选股可视化看板
"""
import os
from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "系统功能说明文档.docx")

doc = Document()

# ==================== 样式设置 ====================
style = doc.styles['Normal']
font = style.font
font.name = '微软雅黑'
font.size = Pt(10.5)
style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
style.paragraph_format.line_spacing = 1.5
style.paragraph_format.space_after = Pt(6)

# 页边距
for section in doc.sections:
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(3.18)
    section.right_margin = Cm(3.18)

# 标题样式
for i in range(1, 4):
    h_style = doc.styles[f'Heading {i}']
    h_font = h_style.font
    h_font.name = '微软雅黑'
    h_style.element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    h_font.color.rgb = RGBColor(0x1F, 0x77, 0xB4)
    if i == 1:
        h_font.size = Pt(22)
        h_font.bold = True
    elif i == 2:
        h_font.size = Pt(16)
        h_font.bold = True
    elif i == 3:
        h_font.size = Pt(13)
        h_font.bold = True

# ==================== 辅助函数 ====================

def add_para(text, bold=False, size=None, color=None, alignment=None, space_after=None):
    """添加段落"""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = '微软雅黑'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    if bold:
        run.bold = True
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor(*color)
    if alignment is not None:
        p.alignment = alignment
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p

def add_code(text):
    """添加代码块样式的段落"""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = 'Consolas'
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    p.paragraph_format.left_indent = Cm(1)
    return p

def add_bullet(text, level=0):
    """添加项目符号列表"""
    p = doc.add_paragraph(text, style='List Bullet')
    p.paragraph_format.left_indent = Cm(1.27 + level * 1.27)
    return p

def add_table_with_style(headers, rows, col_widths=None):
    """创建格式化表格"""
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Light Grid Accent 1'
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # 表头
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.bold = True
                run.font.size = Pt(9)
                run.font.name = '微软雅黑'
                run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

    # 数据行
    for r, row in enumerate(rows):
        for c, val in enumerate(row):
            cell = table.rows[r + 1].cells[c]
            cell.text = str(val)
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(9)
                    run.font.name = '微软雅黑'
                    run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

    if col_widths:
        for i, w in enumerate(col_widths):
            for row in table.rows:
                row.cells[i].width = Cm(w)

    doc.add_paragraph()  # 表后空行
    return table

# ==================== 页眉页脚 ====================
for section in doc.sections:
    header = section.header
    header.is_linked_to_previous = False
    hp = header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("量化选股可视化看板 - 系统功能说明文档")
    hr.font.size = Pt(8)
    hr.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
    hr.font.name = '微软雅黑'
    hr._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

    footer = section.footer
    footer.is_linked_to_previous = False
    fp = footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run("版本 v1.1 | 仅供研究参考，不构成投资建议")
    fr.font.size = Pt(8)
    fr.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
    fr.font.name = '微软雅黑'
    fr._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

# ==================== 封面 ====================
doc.add_paragraph()
doc.add_paragraph()
doc.add_paragraph()

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
tr = title.add_run("量化选股可视化看板")
tr.font.size = Pt(32)
tr.bold = True
tr.font.color.rgb = RGBColor(0x1F, 0x77, 0xB4)
tr.font.name = '微软雅黑'
tr._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

sub = doc.add_paragraph()
sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
sr = sub.add_run("系统功能说明文档")
sr.font.size = Pt(24)
sr.font.color.rgb = RGBColor(0x1F, 0x77, 0xB4)
sr.font.name = '微软雅黑'
sr._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_paragraph()

ver = doc.add_paragraph()
ver.alignment = WD_ALIGN_PARAGRAPH.CENTER
vr = ver.add_run("版本 v1.1 | 2026年6月")
vr.font.size = Pt(12)
vr.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
vr.font.name = '微软雅黑'
vr._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

desc = doc.add_paragraph()
desc.alignment = WD_ALIGN_PARAGRAPH.CENTER
dr = desc.add_run("基于 Tushare Pro 数据源的 A 股量化选股研究平台\n数据来源: Tushare Pro | 前端框架: Plotly Dash\n安全增强: Token 环境变量注入 | 日期动态化: 自动适配最新数据")
dr.font.size = Pt(10)
dr.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
dr.font.name = '微软雅黑'
dr._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

doc.add_page_break()

# ==================== 目录页 ====================
doc.add_heading("目  录", level=1)

toc_items = [
    ("1", "系统概述", "3"),
    ("2", "技术栈说明", "4"),
    ("3", "功能模块详细说明", "5"),
    ("  3.1", "股票查询", "5"),
    ("  3.2", "涨跌幅榜", "6"),
    ("  3.3", "行业概览", "7"),
    ("  3.4", "条件选股", "8"),
    ("  3.5", "因子分析", "9"),
    ("  3.6", "策略回测", "10"),
    ("  3.7", "组合透视", "11"),
    ("  3.8", "信号监测", "12"),
    ("4", "数据流与依赖关系", "13"),
    ("  4.4", "新增模块说明（v1.1）", "15"),
    ("5", "可复用组件说明", "17"),
    ("6", "配置与部署说明", "18"),
    ("7", "术语表", "20"),
]

for num, title_text, page in toc_items:
    p = doc.add_paragraph()
    p.paragraph_format.tab_stops.add_tab_stop(Cm(15.5), alignment=WD_ALIGN_PARAGRAPH.RIGHT, leader=1)
    run = p.add_run(f"{num}  {title_text}")
    run.font.size = Pt(11)
    run.font.name = '微软雅黑'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
    p.add_run("\t")
    pr = p.add_run(page)
    pr.font.size = Pt(11)

doc.add_page_break()

# ==================== 第1章：系统概述 ====================
doc.add_heading("1  系统概述", level=1)

doc.add_heading("1.1  系统简介", level=2)
add_para(
    "量化选股可视化看板（Quant Stock Visualization Dashboard）是一个基于 Python 生态构建的 "
    "A 股量化选股研究平台。系统通过 Tushare Pro 数据接口获取全市场股票数据，经数据管道（Data Pipeline）"
    "清洗、存储至本地 SQLite 数据库，再由数据获取层（Data Fetcher）提供给前端 Plotly Dash 应用，"
    "最终以交互式图表的形式呈现在用户浏览器中。"
)

doc.add_heading("1.2  系统架构", level=2)
add_para("系统采用分层架构设计，数据自底向上流动，各层职责清晰：")

# 架构图文字描述
arch_text = (
    "Tushare Pro API（数据源）\n"
    "       |\n"
    "       v\n"
    "Data Collector（数据采集层：TushareCollector）\n"
    "       |  stock_basic / daily / fina_indicator / income / balancesheet / cashflow\n"
    "       v\n"
    "Data Pipeline（数据管道层：DataPipeline）\n"
    "       |  清洗（ST过滤 / 新股过滤 / 停牌填充） + 存储\n"
    "       v\n"
    "SQLite Database（本地数据库：quant.db）\n"
    "       |  stock_basic / daily / fina_indicator 三张核心表\n"
    "       v\n"
    "Data Loader（数据加载层：data_loader.py）\n"
    "       |  技术因子计算 + 基本面因子合并 + 综合评分\n"
    "       v\n"
    "Data Fetcher（数据获取层：data_fetcher.py）\n"
    "       |  会话级缓存 + 三层回退 + 限流控制\n"
    "       v\n"
    "Plotly Dash Application（Web 前端）\n"
    "       |  8 个功能页面 + 交互式图表 + 响应式布局\n"
    "       v\n"
    "用户浏览器（http://127.0.0.1:8050）"
)
add_code(arch_text)

doc.add_heading("1.3  核心特性", level=2)
add_bullet("全市场覆盖：覆盖 A 股全部上市股票（含 ST 标记），支持按行业、涨跌幅等多维度筛选")
add_bullet("实时行情：通过 Tushare API 获取最新日线行情数据，支持日历选择历史交易日查看")
add_bullet("因子分析：内置技术面因子（动量、波动率、换手率）和基本面因子（PE、PB、ROE 等）的综合评分模型")
add_bullet("策略回测：支持多因子选股策略和动量策略的历史回测，含净值曲线、回撤分析、夏普比率等绩效指标")
add_bullet("组合透视：展示策略持仓权重分布与完整调仓历史记录")
add_bullet("信号监测：基于多因子模型生成最新一期的选股推荐信号，支持排名和评分查看")
add_bullet("多层回退：Tushare API 不可用时自动回退至本地 SQLite 数据库，保证系统可用性")
add_bullet("会话级缓存：热点数据 5 分钟 TTL 缓存，减少 API 调用，提升响应速度")
add_bullet("安全增强：Tushare Token 通过系统环境变量注入，.env 仅保留占位符，杜绝泄露风险")
add_bullet("日期动态化：数据加载器默认获取最新数据，消除硬编码截止日期，确保数据时效性")
add_bullet("模块化架构：独立回测引擎（backtest/）、风险指标计算（risk/）、可视化工具（output/）、测试模块（tests/）")

doc.add_page_break()

# ==================== 第2章：技术栈说明 ====================
doc.add_heading("2  技术栈说明", level=1)

doc.add_heading("2.1  核心技术栈", level=2)

tech_headers = ["技术组件", "版本/说明", "用途"]
tech_rows = [
    ["Python", "3.10+", "系统开发语言，全栈使用"],
    ["Plotly Dash", "2.x", "Web 应用框架，提供交互式数据可视化看板"],
    ["Dash Bootstrap Components", "1.x", "Bootstrap 主题组件，美化界面"],
    ["Plotly", "5.x", "交互式图表库，支持 K 线图、柱形图、热力图、散点图等"],
    ["Tushare Pro", "最新版", "A 股数据接口，提供行情、财务、指数等数据"],
    ["Pandas", "2.x", "数据处理与清洗核心库"],
    ["NumPy", "1.24+", "数值计算基础库"],
    ["SciPy", "1.10+", "科学计算库（统计检验等）"],
    ["SQLAlchemy", "2.x", "ORM 框架，管理 SQLite 数据库连接与操作"],
    ["SQLite", "3.x", "本地轻量数据库，存储股票信息、日线行情、财务数据"],
    ["PyYAML", "6.x", "YAML 配置文件解析（factor_config.yaml）"],
    ["pytest", "7.x", "单元测试框架"],
    ["Logging", "内置", "日志记录，跟踪数据同步与 API 调用状态"],
]
add_table_with_style(tech_headers, tech_rows, col_widths=[4, 4, 7])

doc.add_heading("2.2  项目目录结构", level=2)
tree = (
    "quant-stock-system-master/\n"
    "├── shijuehua_dashboard/          # Dash 看板主目录\n"
    "│   ├── app.py                    # 应用主入口（含自动数据同步）\n"
    "│   ├── dash_config.py            # 全局配置（标题/端口/颜色）\n"
    "│   ├── data_fetcher.py           # 数据获取层（Tushare API 封装 + 会话缓存）\n"
    "│   ├── data_loader.py            # 数据加载层（因子计算/策略运行）\n"
    "│   ├── pages/                    # 页面模块\n"
    "│   │   ├── chaxun.py             # 股票查询页\n"
    "│   │   ├── zhangfu.py            # 涨跌幅榜页\n"
    "│   │   ├── hangye.py             # 行业概览页\n"
    "│   │   ├── shaixuan.py           # 条件选股页\n"
    "│   │   ├── yinzi_fenxi.py        # 因子分析页\n"
    "│   │   ├── celve_huice.py        # 策略回测页\n"
    "│   │   ├── zuhe_toushi.py        # 组合透视页\n"
    "│   │   └── xinhao_jiance.py      # 信号监测页\n"
    "│   ├── components/               # 可复用组件\n"
    "│   │   └── date_picker.py         # 交易日历选择器\n"
    "│   └── assets/\n"
    "│       └── custom.css            # 全局样式\n"
    "├── backtest/                     # 回测引擎（v1.1 新增）\n"
    "│   └── engine.py                 # 含交易成本（佣金/滑点/印花税）的正式回测\n"
    "├── risk/                         # 风险指标模块（v1.1 新增）\n"
    "│   └── metrics.py                # 夏普比率/卡玛比率/最大回撤/胜率等7项指标\n"
    "├── output/                       # 可视化工具（v1.1 新增）\n"
    "│   └── visualization.py          # 共享图表工具（empty_fig / 配色常量）\n"
    "├── tests/                        # 单元测试（v1.1 新增）\n"
    "│   └── test_risk.py              # 风险指标测试用例\n"
    "├── data/                         # 数据处理层\n"
    "│   ├── collector.py              # Tushare 数据采集器\n"
    "│   ├── pipeline.py               # 数据管道编排器\n"
    "│   ├── database.py               # SQLAlchemy 数据库层\n"
    "│   └── cleaner.py                # 数据清洗模块\n"
    "├── factors/                      # 因子计算模块\n"
    "│   ├── technical.py              # 技术类因子（动量/波动率/RSI/MACD）\n"
    "│   ├── fundamental.py            # 基本面因子（PE/PB/ROE/ROA/增长率）\n"
    "│   └── composite.py              # 综合评分（IC/分组收益）\n"
    "├── strategy/                     # 策略模块\n"
    "│   ├── base.py                   # 策略基类（Signal/StrategyConfig）\n"
    "│   ├── multi_factor.py           # 多因子策略\n"
    "│   ├── momentum.py               # 动量策略\n"
    "│   └── rotation.py               # 行业轮动策略\n"
    "├── config/\n"
    "│   ├── settings.py               # 全局配置（含动态Token读取）\n"
    "│   └── factor_config.yaml        # 因子权重配置\n"
    "├── data_store/                   # 本地数据库目录\n"
    "│   └── quant.db                  # SQLite 数据库文件\n"
    "├── .env                          # Token占位符（真实值通过环境变量注入）\n"
    "└── .env.example                  # 环境变量模板\n"
)
add_code(tree)

doc.add_page_break()

# ==================== 第3章：功能模块详细说明 ====================
doc.add_heading("3  功能模块详细说明", level=1)

# ---------- 3.1 股票查询 ----------
doc.add_heading("3.1  股票查询（chaxun.py）", level=2)

add_para("功能名称：", bold=True, size=10.5)
add_para("    股票查询（Stock Query）")
add_para("功能描述：", bold=True, size=10.5)
add_para(
    "    提供按股票代码或名称的模糊搜索功能，选择目标股票后自动加载近 120 个交易日的 "
    "K 线走势图（含成交量副图），同时展示最新行情数据和历史数据表格。"
)
add_para("核心特性：", bold=True, size=10.5)
add_bullet("支持股票代码（如 000001.SZ）和中文名称（如\u201c平安银行\u201d）的模糊搜索")
add_bullet("搜索结果自动标记 ST 股票（前缀 ⚠ 警告标识）")
add_bullet("自动渲染交互式 Candlestick（K 线）图表，支持缩放、平移")
add_bullet("双 Y 轴设计：上方价格 K 线，下方成交量柱状图")
add_bullet("最新行情概览（收盘价、涨跌幅、成交量、成交额、最高/最低/开盘价）")
add_bullet("可展开的历史数据表格（最近 60 条记录，按日期倒序）")

add_para("使用场景：", bold=True, size=10.5)
add_bullet("快速查看某只股票的近期走势与量价关系")
add_bullet("验证选股策略输出的标的股票基本面与技术面表现")
add_bullet("观察 ST 股票的异常波动情况")

add_para("输入参数：", bold=True, size=10.5)
add_table_with_style(
    ["参数名称", "类型", "必填", "说明"],
    [
        ["搜索关键词", "文本", "是", "股票代码（如 000001）或名称（如 平安），至少1个字符"],
        ["选中股票", "下拉选择", "是", "从搜索结果中选择目标股票，自动触发数据加载"],
    ],
    col_widths=[3, 2, 1.5, 8.5]
)

add_para("输出内容：", bold=True, size=10.5)
add_bullet("股票名称、代码（含 ST 标记）")
add_bullet("K 线图（开/高/低/收）+ 成交量柱状图")
add_bullet("最新行情快照（7 项核心指标）")
add_bullet("历史数据表（可排序、可筛选）")

add_para("前置条件：", bold=True, size=10.5)
add_bullet("Tushare Token 已正确配置")
add_bullet("股票基本信息（stock_basic）已同步至本地数据库")

add_para("后置条件：", bold=True, size=10.5)
add_bullet("所选股票的 K 线图与行情数据在页面中成功渲染")
add_bullet("搜索历史对应的下拉选项被更新")

doc.add_page_break()

# ---------- 3.2 涨跌幅榜 ----------
doc.add_heading("3.2  涨跌幅榜（zhangfu.py）", level=2)

add_para("功能名称：", bold=True, size=10.5)
add_para("    涨跌幅榜（Gainers & Losers Board）")
add_para("功能描述：", bold=True, size=10.5)
add_para(
    "    展示指定交易日的全市场涨跌幅排名，包含涨幅榜 Top100 和跌幅榜 Top100。"
    "支持日历选择历史交易日，如果所选日期为非交易日则自动向前查找最近交易日。"
    "基于多层回退策略获取股票名称和行业信息，展示匹配统计。"
)
add_para("核心特性：", bold=True, size=10.5)
add_bullet("双栏布局：左侧涨幅榜 Top100（红色），右侧跌幅榜 Top100（绿色）")
add_bullet("可复用日历组件（DatePicker）选择交易日，默认最新交易日")
add_bullet("非交易日智能回退：自动向前最多查找 5 天，跳过周末")
add_bullet("三层名称匹配策略：Database 类 -> get_stock_list() -> 直接 API 查询")
add_bullet("针对性补查：未匹配的代码合并为一次批量 API 查询，显示匹配统计")
add_bullet("涨跌幅正负值以红/绿色区分，未匹配名称以斜体蓝色标识")
add_bullet("支持数据表格排序、筛选")

add_para("使用场景：", bold=True, size=10.5)
add_bullet("每日复盘：快速浏览当日市场涨跌极端情况")
add_bullet("筛选潜在交易标的：从涨幅榜/跌幅榜中发现异动股票")
add_bullet("历史某日行情回溯（通过日历选择）")

add_para("输入参数：", bold=True, size=10.5)
add_table_with_style(
    ["参数名称", "类型", "必填", "说明"],
    [
        ["选择日期", "日历选择器", "否", "默认最新交易日，支持 2020-01-01 至当日的任意日期"],
        ["刷新按钮", "操作按钮", "否", "手动触发数据重新加载"],
    ],
    col_widths=[3, 3, 1.5, 7.5]
)

add_para("输出内容：", bold=True, size=10.5)
add_bullet("涨幅榜 Top100 表格（代码、名称、行业、收盘价、涨跌幅%、成交量、成交额）")
add_bullet("跌幅榜 Top100 表格（同上结构）")
add_bullet("数据日期标注 + 匹配统计（已匹配数 / 未匹配数）")

add_para("前置条件：", bold=True, size=10.5)
add_bullet("Tushare Token 已正确配置且 daily 接口权限可用")
add_bullet("stock_basic 表中有股票名称和行业数据")

add_para("后置条件：", bold=True, size=10.5)
add_bullet("涨幅榜和跌幅榜表格在页面中正确渲染")
add_bullet("日历选择器与 Store 数据双向同步")

doc.add_page_break()

# ---------- 3.3 行业概览 ----------
doc.add_heading("3.3  行业概览（hangye.py）", level=2)

add_para("功能名称：", bold=True, size=10.5)
add_para("    行业概览（Industry Overview）")
add_para("功能描述：", bold=True, size=10.5)
add_para(
    "    按行业维度汇总全市场股票数据，展示各行业的平均涨跌幅和股票数量。"
    "支持日、周、月、年、5年五个时间周期的切换，并提供行业详情钻取功能——"
    "点击柱形图或下拉选择行业后，展示该行业内全部个股的涨跌幅排名。"
)
add_para("核心特性：", bold=True, size=10.5)
add_bullet("多时间周期切换：日涨跌幅 / 周涨跌幅(5日) / 月涨跌幅(20日) / 年涨跌幅(252日) / 5年涨跌幅(1260日)")
add_bullet("行业涨跌幅柱形图：红色（上涨）、绿色（下跌），支持点击柱形钻取行业详情")
add_bullet("行业明细表格：支持按股票数量或涨跌幅升/降序排列")
add_bullet("行业个股详情：选择行业后展示该行业内所有个股的水平条形图 + 数据表格")
add_bullet("非交易日/无数据日期的自动回退查找")
add_bullet("API 失败时自动从本地 SQLite 数据库兜底")

add_para("使用场景：", bold=True, size=10.5)
add_bullet("行业轮动分析：观察不同时间周期下各行业涨跌表现")
add_bullet("行业板块筛选：快速定位涨幅领先或跌幅领先的行业板块")
add_bullet("个股精选：在目标行业内横向对比个股涨跌幅")

add_para("输入参数：", bold=True, size=10.5)
add_table_with_style(
    ["参数名称", "类型", "必填", "说明"],
    [
        ["时间周期", "下拉选择", "是", "1d（日）/ 5d（周）/ 20d（月）/ 252d（年）/ 1260d（5年）"],
        ["选择行业", "下拉选择", "否", "从行业列表中选择目标行业查看个股详情"],
        ["排序方式", "单选按钮", "否", "按股票数量升/降序 或 按涨跌幅升/降序"],
    ],
    col_widths=[3, 2.5, 1.5, 8]
)

add_para("输出内容：", bold=True, size=10.5)
add_bullet("行业柱形图（x 轴：行业名称，y 轴：平均涨跌幅%）")
add_bullet("行业明细表格（行业、股票数量、平均涨跌幅%、总成交量）")
add_bullet("行业个股水平柱形图（y 轴：股票简称，x 轴：涨跌幅%）")
add_bullet("个股明细表格（代码、名称、收盘价、涨跌幅%、成交量、成交额）")

add_para("前置条件：", bold=True, size=10.5)
add_bullet("Tushare Token 已配置，daily 接口可用")
add_bullet("stock_basic 表中包含正确的行业分类数据")

add_para("后置条件：", bold=True, size=10.5)
add_bullet("各行业涨跌幅柱形图正确渲染，颜色随涨跌变化")
add_bullet("行业个股详情随选择动态更新")

doc.add_page_break()

# ---------- 3.4 条件选股 ----------
doc.add_heading("3.4  条件选股（shaixuan.py）", level=2)

add_para("功能名称：", bold=True, size=10.5)
add_para("    条件选股（Stock Screener）")
add_para("功能描述：", bold=True, size=10.5)
add_para(
    "    根据用户设定的涨跌幅区间和连续上涨天数条件，从全市场最新行情中筛选符合条件的股票。"
    "连续上涨检查通过逐只股票拉取历史数据实现，确保筛选结果的准确性。"
)
add_para("核心特性：", bold=True, size=10.5)
add_bullet("多条件组合筛选：支持最低涨幅、最高涨幅、连续上涨天数三项条件组合")
add_bullet("连续上涨验证：对通过涨跌幅筛选的股票逐只验证最近 N 日是否连续上涨")
add_bullet("自动关联股票名称与行业分类")
add_bullet("结果表格支持排序、筛选、数据条件着色（正涨幅红色加粗）")
add_bullet("最多返回 50 条符合条件的结果")

add_para("使用场景：", bold=True, size=10.5)
add_bullet("筛选连涨强势股：发现连续多日上涨的强势标的")
add_bullet("设定涨幅区间筛选：锁定当日涨幅在特定范围内的股票")
add_bullet("构建初步观察池：将筛选结果作为进一步分析的候选池")

add_para("输入参数：", bold=True, size=10.5)
add_table_with_style(
    ["参数名称", "类型", "必填", "说明"],
    [
        ["最低涨幅(%)", "数值输入", "否", "涨跌幅下限过滤，默认 0，为空时不过滤"],
        ["最高涨幅(%)", "数值输入", "否", "涨跌幅上限过滤，为空时不过滤"],
        ["连续上涨天数", "数值输入", "否", "0~10 天，0 表示不检查连续性，>1 时逐只验证"],
        ["筛选按钮", "操作按钮", "是", "点击执行条件选股查询"],
    ],
    col_widths=[3.5, 2.5, 1.5, 7.5]
)

add_para("输出内容：", bold=True, size=10.5)
add_bullet("筛选结果表格（代码、名称、行业、收盘价、涨跌幅%、成交量、成交额）")
add_bullet("结果统计信息（共 N 只符合条件）")

add_para("前置条件：", bold=True, size=10.5)
add_bullet("Tushare 最新行情数据可获取（get_latest_daily_all）")
add_bullet("stock_basic 表中有股票列表数据")
add_bullet("连续上涨检查需要单只股票历史数据接口可用")

add_para("后置条件：", bold=True, size=10.5)
add_bullet("筛选结果表格正确渲染，无数据时显示提示信息")

doc.add_page_break()

# ---------- 3.5 因子分析 ----------
doc.add_heading("3.5  因子分析（yinzi_fenxi.py）", level=2)

add_para("功能名称：", bold=True, size=10.5)
add_para("    因子分析（Factor Analysis）")
add_para("功能描述：", bold=True, size=10.5)
add_para(
    "    对系统的多因子模型进行诊断分析，包含三个核心图表：Rank IC 时序分析"
    "（评估因子对未来收益的预测能力）、因子相关性矩阵（检测因子间多重共线性）、"
    "分组收益率分布（验证因子评分的单调性）。数据来源于包含技术面和基本面因子的综合日线数据集。"
)
add_para("核心特性：", bold=True, size=10.5)
add_bullet("Rank IC 时序图：展示多周期（5/10/20日）的 Rank IC 和累计 IC 曲线")
add_bullet("基准线标注：IC 图含 y=0 水平参考线，便于判断因子方向性")
add_bullet("因子相关性热力图：基于 Pearson 相关系数的红蓝渐变色矩阵")
add_bullet("分组收益率柱形图：按因子评分分 10 组，各组平均未来 20 日收益率")
add_bullet("多空收益差 (Spread) 标注：Top 组与 Bottom 组的收益率差值")
add_bullet("静态渲染模式：页面加载时直接计算并渲染，无需用户操作")

add_para("使用场景：", bold=True, size=10.5)
add_bullet("因子有效性评估：通过 IC 时序判断因子预测能力的稳定性和衰减规律")
add_bullet("因子相关性诊断：发现高度共线性的因子对，为因子筛选提供依据")
add_bullet("因子分层效果验证：确认因子评分分组后收益率的单调性")

add_para("输入参数：", bold=True, size=10.5)
add_table_with_style(
    ["参数名称", "类型", "必填", "说明"],
    [
        ["无", "—", "—", "页面为静态渲染，加载时自动计算全部图表"],
    ],
    col_widths=[3, 2.5, 1.5, 8]
)

add_para("输出内容：", bold=True, size=10.5)
add_bullet("Rank IC 时序图（5日 / 10日 / 20日 Rank IC 曲线 + 累计 IC 曲线）")
add_bullet("因子相关性热力图（各因子两两之间的 Pearson 相关系数）")
add_bullet("分组收益率分布柱形图（10 组平均收益率 + Spread 值）")

add_para("前置条件：", bold=True, size=10.5)
add_bullet("本地 SQLite 数据库中有足够的日线数据（建议 2023年至今）")
add_bullet("factor_config.yaml 中配置了有效的因子列表")
add_bullet("数据加载器（data_loader）的因子计算模块正常运行")

add_para("后置条件：", bold=True, size=10.5)
add_bullet("三个图表在页面中正确渲染，数据不足时显示提示信息")

doc.add_page_break()

# ---------- 3.6 策略回测 ----------
doc.add_heading("3.6  策略回测（celve_huice.py）", level=2)

add_para("功能名称：", bold=True, size=10.5)
add_para("    策略回测（Strategy Backtest）")
add_para("功能描述：", bold=True, size=10.5)
add_para(
    "    对内置量化策略进行历史回测，计算并展示关键绩效指标。支持多因子选股策略和动量策略，"
    "用户可自定义持仓数量与调仓频率。系统使用等权再平衡方式模拟组合运作，"
    "生成净值曲线和回撤分析图，并提供完整的绩效指标卡。"
)
add_para("核心特性：", bold=True, size=10.5)
add_bullet("双策略支持：多因子选股（Multi-Factor）和动量策略（Momentum）")
add_bullet("可调参数：持仓数量（5~50只）、调仓频率（月度 M / 周度 W）")
add_bullet("六大绩效指标卡：累计收益、年化收益、年化波动、夏普比率、最大回撤、日胜率")
add_bullet("策略净值曲线：含最大回撤区间红色阴影标注")
add_bullet("回撤分析图：每日回撤百分比曲线")
add_bullet("指标颜色编码：正值绿色、负值红色，便于快速判断")

add_para("使用场景：", bold=True, size=10.5)
add_bullet("策略效果评估：量化评估多因子策略在历史数据上的表现")
add_bullet("参数优化对比：切换持仓数量和调仓频率，观察绩效指标变化")
add_bullet("策略比较：在多因子和动量策略之间进行横向对比")

add_para("输入参数：", bold=True, size=10.5)
add_table_with_style(
    ["参数名称", "类型", "必填", "说明"],
    [
        ["策略", "下拉选择", "是", "multi_factor（多因子选股）或 momentum（动量策略）"],
        ["持仓数量", "数值输入", "是", "5~50 只，默认 20，步长 5"],
        ["调仓频率", "下拉选择", "是", "M（月度）或 W（周度），默认 M"],
        ["重新计算按钮", "操作按钮", "是", "触发回测重新计算"],
    ],
    col_widths=[3, 2.5, 1.5, 8]
)

add_para("输出内容：", bold=True, size=10.5)
add_bullet("绩效指标卡（累计收益 / 年化收益 / 年化波动 / 夏普比率 / 最大回撤 / 日胜率）")
add_bullet("策略净值曲线图（含最大回撤区间高亮）")
add_bullet("回撤分析图")

add_para("前置条件：", bold=True, size=10.5)
add_bullet("本地 SQLite 数据库中有足量的日线数据用于回测")
add_bullet("因子配置（factor_config.yaml）已正确设置")
add_bullet("data_loader 的策略运行模块正常")

add_para("后置条件：", bold=True, size=10.5)
add_bullet("净值曲线、回撤图、绩效指标卡全部正确渲染")

doc.add_page_break()

# ---------- 3.7 组合透视 ----------
doc.add_heading("3.7  组合透视（zuhe_toushi.py）", level=2)

add_para("功能名称：", bold=True, size=10.5)
add_para("    组合透视（Portfolio Perspective）")
add_para("功能描述：", bold=True, size=10.5)
add_para(
    "    展示策略运行后生成的投资组合持仓结构和完整调仓历史。用户可查看最新一期的"
    "持仓权重分布（柱形图）和每一期调仓的详细记录，包括买入/卖出操作、权重分配和评分。"
)
add_para("核心特性：", bold=True, size=10.5)
add_bullet("持仓权重柱形图：最新一期策略持仓的权重百分比分布")
add_bullet("调仓记录表：展示每次调仓的日期、股票代码、权重、操作类型（buy）和评分")
add_bullet("买入操作以绿色加粗标识")
add_bullet("支持策略类型和持仓数量的自定义调整")

add_para("使用场景：", bold=True, size=10.5)
add_bullet("持仓结构分析：查看策略推荐的仓位分布是否合理")
add_bullet("调仓跟踪：追溯策略的历史调仓决策")
add_bullet("组合风险检查：确认是否存在单只股票权重过高的情况")

add_para("输入参数：", bold=True, size=10.5)
add_table_with_style(
    ["参数名称", "类型", "必填", "说明"],
    [
        ["策略", "下拉选择", "是", "multi_factor（多因子选股）或 momentum（动量策略）"],
        ["持仓数量", "数值输入", "是", "5~50 只，默认 20，步长 5"],
        ["刷新按钮", "操作按钮", "是", "重新运行策略并更新持仓和调仓记录"],
    ],
    col_widths=[3, 2.5, 1.5, 8]
)

add_para("输出内容：", bold=True, size=10.5)
add_bullet("最新持仓权重分布柱形图（x 轴：股票代码，y 轴：权重百分比）")
add_bullet("调仓记录数据表（调仓日期 / 股票代码 / 权重 / 操作 / 评分）")

add_para("前置条件：", bold=True, size=10.5)
add_bullet("回测数据完整可用")
add_bullet("策略信号生成模块正常运行")

add_para("后置条件：", bold=True, size=10.5)
add_bullet("持仓柱形图和调仓记录表正确渲染")

doc.add_page_break()

# ---------- 3.8 信号监测 ----------
doc.add_heading("3.8  信号监测（xinhao_jiance.py）", level=2)

add_para("功能名称：", bold=True, size=10.5)
add_para("    信号监测（Signal Monitoring）")
add_para("功能描述：", bold=True, size=10.5)
add_para(
    "    展示最新一期的量化选股推荐信号。基于内置策略（多因子选股/动量策略）生成"
    "选股推荐列表，按评分从高到低排序，标注排名和权重。用户可调整策略类型和推荐数量。"
)
add_para("核心特性：", bold=True, size=10.5)
add_bullet("最新选股推荐列表：按综合评分降序排列，排名前 5 的股票以绿色高亮")
add_bullet("双策略切换：多因子选股（multi_factor）和动量策略（momentum）")
add_bullet("可调推荐数量：10~100 只，默认 30，步长 10")
add_bullet("调仓日期标注：显示当前信号对应的调仓日期")
add_bullet("手动刷新机制：用户点击\u201c刷新\u201d按钮后重新生成信号")
add_bullet("页面加载时自动渲染初始结果")

add_para("使用场景：", bold=True, size=10.5)
add_bullet("每日选股参考：查看策略推荐的最新选股列表作为交易参考")
add_bullet("信号质量跟踪：对比不同时期的信号与实际走势")
add_bullet("策略择优：比较多因子策略和动量策略的推荐差异")

add_para("输入参数：", bold=True, size=10.5)
add_table_with_style(
    ["参数名称", "类型", "必填", "说明"],
    [
        ["策略", "下拉选择", "是", "multi_factor（多因子选股）或 momentum（动量策略）"],
        ["推荐数量", "数值输入", "是", "10~100 只，默认 30，步长 10"],
        ["刷新按钮", "操作按钮", "是", "重新运行策略并生成最新选股推荐"],
    ],
    col_widths=[3, 2.5, 1.5, 8]
)

add_para("输出内容：", bold=True, size=10.5)
add_bullet("调仓日期 + 推荐总数统计信息")
add_bullet("选股推荐数据表（排名 / 股票代码 / 调仓日期 / 权重 / 评分）")
add_bullet("前 5 名股票绿色高亮")

add_para("前置条件：", bold=True, size=10.5)
add_bullet("本地数据库有完整的因子日线数据")
add_bullet("策略信号生成模块正常")

add_para("后置条件：", bold=True, size=10.5)
add_bullet("选股推荐列表在页面正确渲染，支持排序和筛选")

doc.add_page_break()

# ==================== 第4章：数据流与依赖关系 ====================
doc.add_heading("4  数据流与依赖关系", level=1)

doc.add_heading("4.1  完整数据流向", level=2)
add_para("数据从外部 API 到前端浏览器的完整流向如下：")

dataflow = (
    "阶段 1 — 数据采集 (collector.py)\n"
    "  TushareCollector 调用 Tushare Pro API:\n"
    "    - stock_basic   → 全部上市股票基本信息\n"
    "    - daily         → 日线行情（开/高/低/收/量/额）\n"
    "    - fina_indicator → 财务指标（PE/PB/ROE/ROA等）\n"
    "    - income / balancesheet / cashflow → 财务报表（可选，需权限）\n"
    "  内置重试机制（3次）+ 限流控制（200次/分钟）\n"
    "\n"
    "阶段 2 — 数据管道 (pipeline.py)\n"
    "  DataPipeline 编排整个流程:\n"
    "    - sync_stock_basic()  → 下载并存储股票列表\n"
    "    - sync_daily()        → 下载并存储日线行情\n"
    "    - sync_daily_incremental() → 增量更新最近交易日数据\n"
    "    - sync_financials()   → 下载并存储财务数据\n"
    "  数据清洗处理:\n"
    "    - filter_st_stocks()     → 过滤 ST 股票\n"
    "    - filter_new_stocks()    → 过滤上市不足 60 天的新股\n"
    "    - fill_suspended_prices() → 停牌股票前向填充价格\n"
    "    - align_to_trade_dates()  → 对齐交易日历\n"
    "\n"
    "阶段 3 — 本地存储 (database.py)\n"
    "  Database 类基于 SQLAlchemy 管理 SQLite:\n"
    "    - stock_basic 表     → 股票基本信息\n"
    "    - daily 表           → 日线行情（按 ts_code + trade_date 索引）\n"
    "    - fina_indicator 表  → 财务指标数据\n"
    "  支持: write_df / read_sql / table_exists / get_table_names\n"
    "\n"
    "阶段 4 — 数据加载 (data_loader.py)\n"
    "  Data Loader 从本地 DB 读取并加工:\n"
    "    - load_daily_data()        → 日线 + 技术因子计算\n"
    "    - load_fina_data()         → 财务数据 + 基本面因子计算\n"
    "    - load_daily_with_factors()→ 合并技术面+基本面因子 + 综合评分\n"
    "  因子计算类型:\n"
    "    - 技术因子: momentum_20d/60d/120d, volatility_20d, turnover_rate\n"
    "    - 基本面因子: pe_ratio, pb_ratio, roe, roa, gross_margin, eps_yoy 等\n"
    "    - 综合评分: 按 factor_config.yaml 权重计算加权评分\n"
    "\n"
    "阶段 5 — 数据获取层 (data_fetcher.py)\n"
    "  为前端页面提供统一的数据接口:\n"
    "    - search_stock()          → 股票搜索\n"
    "    - get_stock_with_history()→ 个股K线\n"
    "    - get_gainers()           → 涨跌幅榜\n"
    "    - get_industry_summary()  → 行业汇总\n"
    "    - get_industry_stocks()   → 行业个股\n"
    "    - screen_stocks()         → 条件选股\n"
    "  会话级缓存: 5 分钟 TTL，减少重复 API 调用\n"
    "\n"
    "阶段 6 — Dash 前端渲染\n"
    "  Plotly Dash 应用:\n"
    "    - 8 个 Tab 页面的布局渲染\n"
    "    - Callback 驱动的交互逻辑\n"
    "    - Plotly 图表 + Dash DataTable 数据展示\n"
    "    - Bootstrap 主题样式\n"
)
add_code(dataflow)

doc.add_heading("4.2  三层回退策略", level=2)
add_para(
    "系统在获取股票列表时设计了三层回退策略（_try_get_stock_list 函数），确保各种场景下的健壮性："
)
add_bullet("第一层 — Database 类（最高优先级）：通过 SQLAlchemy 从本地 SQLite 读取，不依赖外部 API，无频率限制")
add_bullet("第二层 — get_stock_list()：调用 data_fetcher 的缓存层，内置 API 重试 + raw sqlite3 兜底")
add_bullet("第三层 — 直接 API 调用：绕过所有缓存直接调用 Tushare stock_basic 接口，作为最后手段")

add_para("涨跌幅榜的名称匹配同样采用类似的多层策略：")
add_bullet("先尝试 merge 本地 stock_basic 表获取名称和行业")
add_bullet("对未匹配的代码合并为一次批量 stock_basic API 查询（ts_code 参数）")
add_bullet("最终未匹配的名称标记为\u201c未匹配名称\u201d，行业标记为\u201c未匹配行业\u201d")

doc.add_heading("4.3  模块依赖关系", level=2)

dep_headers = ["层级", "模块/文件", "依赖的上游模块"]
dep_rows = [
    ["前端", "app.py + pages/*.py", "data_fetcher.py / data_loader.py / output/visualization.py"],
    ["前端", "components/date_picker.py", "无（独立可复用组件）"],
    ["数据获取", "data_fetcher.py", "data/database.py / config/settings.py / Tushare API"],
    ["数据加载", "data_loader.py", "backtest/engine.py / data/pipeline.py / data/database.py / factors/*.py / strategy/*.py"],
    ["回测引擎", "backtest/engine.py", "strategy/*.py / config/settings.py（v1.1 新增）"],
    ["风险指标", "risk/metrics.py", "config/settings.py / pandas / numpy（v1.1 新增）"],
    ["可视化工具", "output/visualization.py", "plotly（v1.1 新增）"],
    ["因子计算", "factors/*.py", "data/pipeline.py / config/factor_config.yaml"],
    ["策略引擎", "strategy/*.py", "factors/composite.py / factors/technical.py"],
    ["数据管道", "data/pipeline.py", "data/collector.py / data/database.py / data/cleaner.py"],
    ["数据采集", "data/collector.py", "config/settings.py / Tushare API"],
    ["数据存储", "data/database.py", "config/settings.py / SQLite"],
    ["配置", "config/settings.py", ".env 文件 / 系统环境变量（Tushare Token）"],
    ["测试", "tests/test_risk.py", "risk/metrics.py / pytest（v1.1 新增）"],
]
add_table_with_style(dep_headers, dep_rows, col_widths=[2, 4.5, 8.5])

doc.add_heading("4.4  新增模块说明（v1.1）", level=2)

doc.add_heading("4.4.1  回测引擎（backtest/engine.py）", level=3)
add_para("模块描述：", bold=True, size=10.5)
add_para(
    "    独立的回测引擎模块，将原本嵌入在 data_loader.py 中的简易回测逻辑重构为正式模块。"
    "支持完整的交易成本模拟，包括佣金（默认万3）、滑点（默认0.1%）和印花税（仅卖出，0.1%）。"
    "每次调仓时自动扣除交易成本，回测结果更贴近真实市场环境。"
)
add_para("核心接口：", bold=True, size=10.5)
add_code(
    "def run_backtest(daily_df, signals, config, initial_capital=1_000_000,\n"
    "                 commission=0.0003, slippage=0.001, stamp_tax=0.001) -> pd.DataFrame\n"
    "\n"
    "参数:\n"
    "    daily_df:  包含所有股票日线数据的 DataFrame\n"
    "    signals:   策略生成的 Signal 列表\n"
    "    config:    StrategyConfig（可选，用于仓位管理）\n"
    "    initial_capital: 初始资金，默认100万\n"
    "    commission/slippage/stamp_tax: 交易成本参数\n"
    "\n"
    "返回:\n"
    "    DataFrame，包含 trade_date、nav、n_holdings、daily_ret、peak、drawdown 列"
)

doc.add_heading("4.4.2  风险指标模块（risk/metrics.py）", level=3)
add_para("模块描述：", bold=True, size=10.5)
add_para(
    "    从净值序列中计算量化策略常用的7项绩效指标，将原本分散在 celve_huice.py 页面中的"
    "计算逻辑统一封装。内置颜色编码（正值绿色、负值红色），可直接用于 Dash 前端渲染。"
)
add_para("核心函数：", bold=True, size=10.5)
add_table_with_style(
    ["函数名", "返回值", "说明"],
    [
        ["compute_total_return(nav)", "float", "累计收益率 = 最终净值 / 初始净值 - 1"],
        ["compute_annualized_return(nav)", "float", "年化收益率（默认252交易日/年）"],
        ["compute_annualized_volatility(nav)", "float", "年化波动率 = 日收益率 std × sqrt(252)"],
        ["compute_sharpe_ratio(nav)", "float", "夏普比率 = (年化收益 - 无风险利率) / 年化波动"],
        ["compute_max_drawdown(nav)", "Tuple", "返回 (最大回撤%, 峰值索引, 谷底索引)"],
        ["compute_win_rate(nav)", "float", "日胜率 = 日收益 > 0 的天数占比"],
        ["compute_calmar_ratio(nav)", "float", "卡玛比率 = 年化收益 / |最大回撤|"],
        ["compute_metrics(nav)", "Dict", "一键计算全部指标，返回 label → {value, color} 字典"],
    ],
    col_widths=[5, 2, 8],
)

doc.add_heading("4.4.3  可视化工具（output/visualization.py）", level=3)
add_para("模块描述：", bold=True, size=10.5)
add_para(
    "    消除4个页面文件中重复定义的 _empty_fig() 函数和 _format_date() 函数，"
    "统一为共享模块。同时提供项目通用配色常量（RED/GREEN/BLUE/GRAY），"
    "确保全站视觉风格一致。"
)
add_para("核心接口：", bold=True, size=10.5)
add_code(
    "def empty_fig(msg: str, height: int = 300) -> go.Figure\n"
    "    # 生成带居中提示文字的空图表，用于数据加载前/数据缺失时的占位\n"
    "\n"
    "def format_date_str(raw: object) -> str\n"
    "    # 将 20250101 格式化为 2025-01-01 显示格式\n"
    "\n"
    "常量:\n"
    "    RED='#d62728'   GREEN='#2ca02c'   BLUE='#1f77b4'   GRAY='#999'"
)

doc.add_heading("4.4.4  安全增强与日期优化", level=3)
add_para("Token 安全增强：", bold=True, size=10.5)
add_bullet(".env 文件仅保留占位符 TUSHARE_TOKEN=your_token_here，与 .env.example 保持一致")
add_bullet("真实 Token 通过系统环境变量注入（settings.py 优先读取 os.environ）")
add_bullet("完全消除 Token 因截图、备份、误提交而泄露的风险")

add_para("日期动态化：", bold=True, size=10.5)
add_bullet("data_loader.py 中 load_daily_data() 和 load_daily_with_factors() 的 end_date 参数默认值改为 None")
add_bullet("运行时自动取 datetime.now().strftime('%Y%m%d')，始终加载最新数据")
add_bullet("消除原硬编码 end_date='20250624' 导致的数据过期问题")

doc.add_page_break()

# ==================== 第5章：可复用组件说明 ====================
doc.add_heading("5  可复用组件说明", level=1)

doc.add_heading("5.1  交易日历选择器（date_picker.py）", level=2)

add_para("组件名称：", bold=True, size=10.5)
add_para("    交易日历选择器（Trading Date Picker）")

add_para("组件描述：", bold=True, size=10.5)
add_para(
    "    一个封装了 Dash DatePickerSingle + dcc.Store 的可复用组件，为各页面提供统一的日期选择功能。"
    "自动默认为最近一个交易日（跳过周末），日期范围限定为 2020-01-01 至当日。"
)

add_para("组件接口：", bold=True, size=10.5)
add_code(
    "def render_date_picker(prefix=\"date\"):\n"
    "    \"\"\"\n"
    "    参数:\n"
    "        prefix: 字符串前缀，用于生成唯一的 Store ID 和 Picker ID\n"
    "    返回:\n"
    "        (html元素, store_id, picker_id)\n"
    "        - html元素: 包含 Label + DatePickerSingle + dcc.Store 的 Div\n"
    "        - store_id:  dcc.Store 组件的 ID（用于存储选中日期）\n"
    "        - picker_id: DatePickerSingle 组件的 ID（用于绑定回调）\n"
    "    \"\"\""
)

add_para("使用方式：", bold=True, size=10.5)
add_bullet("调用 render_date_picker(prefix=\u201cmy-page\u201d) 获取三个返回值")
add_bullet("在 get_layout() 中将返回的 html 元素嵌入页面布局")
add_bullet("在页面文件中注册回调：监听 picker_id 的 date 属性变化，更新 store_id 的 data")
add_bullet("其他回调通过 store_id 的 data 读取当前选中的日期")

add_para("已集成页面：", bold=True, size=10.5)
add_bullet("涨跌幅榜（zhangfu.py）\u2014\u2014 prefix=\u201czf-date\u201d")

add_para("设计优势：", bold=True, size=10.5)
add_bullet("通过 prefix 参数隔离不同页面的 Store/Picker ID，避免 ID 冲突")
add_bullet("Store 机制解耦了日期选择和数据加载，页面回调只需监听 Store 而非 Picker")
add_bullet("自动计算最近交易日，避免用户选择非交易日期")

doc.add_page_break()

# ==================== 第6章：配置与部署说明 ====================
doc.add_heading("6  配置与部署说明", level=1)

doc.add_heading("6.1  环境配置", level=2)

add_para("6.1.1  Tushare Token 配置", bold=True)
add_para(
    "系统依赖 Tushare Pro 数据接口，需要有效的 API Token。配置方式（优先级从高到低）："
)
add_bullet("系统环境变量（推荐）：export TUSHARE_TOKEN=your_token（Linux/Mac）或 $env:TUSHARE_TOKEN='your_token'（PowerShell）")
add_bullet("永久环境变量：[Environment]::SetEnvironmentVariable('TUSHARE_TOKEN', 'your_token', 'User')")
add_bullet(".env 文件（备份方案）：在项目根目录 .env 文件中填写 TUSHARE_TOKEN=your_token")
add_bullet("config/settings.py 默认值：不建议修改，系统优先使用环境变量")
add_para("安全提示：", bold=True, size=10.5)
add_para(
    "    .env 文件已纳入 .gitignore，不随代码提交。推荐使用系统环境变量方式，"
    "避免 Token 在截图、备份、聊天分享中意外泄露。Tushare 积分额度与账户绑定，"
    "Token 泄露可能导致他人消耗您的 API 配额。"
)

add_para("6.1.2  系统配置项（config/settings.py）", bold=True)

cfg_headers = ["配置项", "默认值", "说明"]
cfg_rows = [
    ["TUSHARE_TOKEN", "your_token_here", "Tushare Pro API 访问令牌"],
    ["TUSHARE_RETRY_COUNT", "3", "API 调用失败重试次数"],
    ["TUSHARE_RETRY_SLEEP", "5", "重试间隔（秒）"],
    ["TUSHARE_CALL_LIMIT", "200", "每分钟最大 API 调用次数（免费版）"],
    ["DATABASE_URL", "sqlite:///data_store/quant.db", "SQLite 数据库连接地址"],
    ["STOCK_INDEX", "hs300", "默认股票池指数（hs300/zz500/all）"],
    ["EXCLUDE_ST", "True", "是否排除 ST 股票"],
    ["EXCLUDE_NEW_DAYS", "60", "排除上市不足 N 天的新股"],
    ["INITIAL_CAPITAL", "1,000,000", "回测初始资金"],
    ["COMMISSION_RATE", "0.0003", "交易佣金费率（万3）"],
    ["SLIPPAGE_RATE", "0.001", "滑点费率（0.1%）"],
    ["STAMP_TAX", "0.001", "印花税（仅卖出）"],
    ["BENCHMARK", "000300.SH", "基准指数（沪深300）"],
    ["RISK_FREE_RATE", "0.03", "无风险利率（3%）"],
    ["REBALANCE_FREQ", "M", "默认调仓频率（M:月 / W:周）"],
    ["TOP_N_STOCKS", "20", "默认持仓数量"],
    ["MAX_WEIGHT", "0.10", "单只股票最大权重（10%）"],
    ["MIN_WEIGHT", "0.01", "单只股票最小权重（1%）"],
]
add_table_with_style(cfg_headers, cfg_rows, col_widths=[4, 3.5, 7.5])

doc.add_heading("6.2  部署步骤", level=2)

add_para("步骤 1：安装依赖", bold=True, size=10.5)
add_code("pip install dash dash-bootstrap-components plotly pandas numpy tushare sqlalchemy python-dotenv pyyaml")

add_para("步骤 2：配置 Token", bold=True, size=10.5)
add_code("echo TUSHARE_TOKEN=your_actual_token > .env")

add_para("步骤 3：启动应用", bold=True, size=10.5)
add_code("cd quant-stock-system-master\npython shijuehua_dashboard/app.py")

add_para("步骤 4：访问看板", bold=True, size=10.5)
add_code("浏览器打开 http://127.0.0.1:8050")

add_para("首次启动说明：", bold=True, size=10.5)
add_para(
    "应用启动时会自动检查本地数据库是否为空。如果 quant.db 中没有数据表，"
    "系统会自动执行三步数据同步：[1/3] 股票基本信息 → [2/3] 日线行情 → [3/3] 财务数据。"
    "如果某些接口权限不足（如财务数据），系统会跳过并继续启动，相应功能页面将显示\u201c暂无数据\u201d。"
)

doc.add_heading("6.3  运行环境要求", level=2)
add_bullet("操作系统：Windows / macOS / Linux")
add_bullet("Python 版本：3.8 及以上")
add_bullet("内存：建议 4GB 以上（加载全市场数据时需较大内存）")
add_bullet("磁盘空间：SQLite 数据库约需 500MB ~ 2GB（取决于数据时间跨度）")
add_bullet("网络：需要稳定的互联网连接访问 Tushare API")
add_bullet("Tushare 积分要求：至少 120 积分（stock_basic + daily 接口权限）")

doc.add_page_break()

# ==================== 第7章：术语表 ====================
doc.add_heading("7  术语表", level=1)

term_headers = ["术语", "英文/缩写", "说明"]
term_rows = [
    ["Tushare Pro", "Tushare Pro API", "国内开源 A 股数据接口平台，提供行情、财务、指数等数据"],
    ["Plotly Dash", "Dash", "基于 Plotly 的 Python Web 应用框架，用于构建交互式数据看板"],
    ["SQLite", "SQLite", "轻量级关系型数据库，本系统的本地存储方案"],
    ["SQLAlchemy", "SQLAlchemy ORM", "Python 的 SQL 工具包和 ORM 框架，管理数据库操作"],
    ["Data Pipeline", "数据管道", "连接数据采集、清洗、存储的编排层"],
    ["Data Fetcher", "数据获取层", "为前端页面提供数据接口的中间层"],
    ["Data Loader", "数据加载层", "从数据库加载数据并进行因子计算的模块"],
    ["Pandas DataFrame", "DataFrame", "二维表格数据结构，系统内数据传递的载体"],
    ["因子 (Factor)", "Factor", "用于预测股票收益的量化指标，分技术面和基本面两类"],
    ["技术因子", "Technical Factor", "基于量价数据计算的因子（动量、波动率、换手率等）"],
    ["基本面因子", "Fundamental Factor", "基于财务报表计算的因子（PE、PB、ROE 等）"],
    ["Rank IC", "Rank Information Coefficient", "因子评分与未来收益的秩相关系数，衡量因子预测能力"],
    ["多空收益差", "Spread / Long-Short Return", "最高分组与最低分组的收益率差值"],
    ["多因子策略", "Multi-Factor Strategy", "综合多个因子评分进行选股的量化策略"],
    ["动量策略", "Momentum Strategy", "基于过去 N 期收益率进行选股的策略"],
    ["回测 (Backtest)", "Backtest", "在历史数据上模拟策略运行，评估策略表现"],
    ["交易成本", "Transaction Cost", "佣金 + 滑点 + 印花税，回测引擎初始资金100万，万3佣金"],
    ["净值 (NAV)", "Net Asset Value", "策略组合的单位净值"],
    ["夏普比率", "Sharpe Ratio", "(年化收益 - 无风险利率) / 年化波动，衡量风险调整后收益"],
    ["卡玛比率", "Calmar Ratio", "年化收益 / |最大回撤|，衡量单位回撤的收益回报"],
    ["最大回撤", "Max Drawdown", "净值从峰值到谷底的最大跌幅百分比"],
    ["调仓 (Rebalance)", "Rebalance", "按策略信号定期调整持仓组合的操作"],
    ["Callback", "Dash Callback", "Dash 框架中的回调机制，实现 UI 交互与数据联动"],
    ["Store", "dcc.Store", "Dash 的客户端状态存储组件，用于在回调间传递数据"],
    ["TTL 缓存", "Time-To-Live Cache", "带过期时间的缓存策略，本系统默认 5 分钟"],
    ["ST 股票", "ST / *ST Stock", "交易所特别处理的股票，存在退市风险"],
    ["三层回退", "Three-Tier Fallback", "Database → get_stock_list → 直接 API 的多级数据获取策略"],
    ["环境变量注入", "Env Var Injection", "通过 os.environ 读取 Token，避免硬编码在代码或配置文件中（v1.1）"],
    ["动态日期", "Dynamic Date", "end_date 参数默认取 datetime.now()，消除硬编码截止日期（v1.1）"],
]
add_table_with_style(term_headers, term_rows, col_widths=[3.5, 4, 7.5])

# ==================== 文档结尾 ====================
doc.add_paragraph()
doc.add_paragraph()

end_p = doc.add_paragraph()
end_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
end_r = end_p.add_run("— 文档结束 —")
end_r.font.size = Pt(10)
end_r.font.color.rgb = RGBColor(0x99, 0x99, 0x99)
end_r.font.name = '微软雅黑'
end_r._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')

# ==================== 保存 ====================
doc.save(OUTPUT_PATH)
print(f"文档已生成: {OUTPUT_PATH}")
