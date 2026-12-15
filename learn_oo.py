from html import escape
from pathlib import Path
import json
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import time
import random

# 设置页面配置
st.set_page_config(
    page_title="Chinese Reading Practice"
    if st.session_state.get("ui_language") == "English"
    else "汉字随机显示器",
    layout="centered",
)

language = st.radio(
    "语言 / Language",
    ["中文", "English"],
    horizontal=True,
    key="ui_language",
)


def tr(chinese, english):
    return english if language == "English" else chinese

@st.cache_data
def load_data():
    grid = pd.read_csv(Path(__file__).with_name("fast45.csv"), header=None).dropna()
    return [str(character) for row in grid.itertuples(index=False, name=None) for character in row]


@st.cache_data
def load_json(filename):
    return json.loads(Path(__file__).with_name(filename).read_text(encoding="utf-8"))


# 按现有字表编写的儿童练习词，按主题排列。
PRACTICE_WORDS = """
大人 人口 大小 多少 上下 上面 下面
爸爸 妈妈 爷爷 奶奶 哥哥 姐姐 弟弟 妹妹 外婆 外公 宝宝 孩子 家人
太阳 月亮 星星 白云 山水 田地 石头 树木 木头 花草 树叶 小草
春天 夏天 秋天 冬天 春夏秋冬 四季 下雨 雨水 大风 下雪 雪花 雪人
小鸡 小鸟 小鱼 小狗 小猫 白兔 小鸭 公鸡 大象 老虎 狮子 小猪 兔子 松鼠 青蛙
小羊 山羊 小牛 小马 河马 狐狸 熊猫 猴子 动物 羽毛 尾巴
红花 绿叶 蓝天 白雪
同学 学生 学习 小学 书包 看书 写字 认字 文字 文具 尺子 笔盒 纸条
桌子 椅子 门口 窗口 床上 屋里 门外 左右 左手 右手 手心 回家 开门 关门
眼睛 耳朵 鼻子 嘴巴 眉毛 手指 拇指 脸上 身上 个子 力气
起床 早上 早饭 中午 上午 下午 晚上 晚饭 睡觉 午睡 闹钟 一会儿
今天 昨天 明天 这边 前面 后面 旁边 里面 外面 对面 远近
吃饭 米饭 面条 肚子 鱼肉 羊肉 鸡肉 香甜 水果 西瓜 萝卜
洗手 洗脸 游泳 跳高 唱歌 画画 游戏 打球
朋友 好友 快乐 开心 高兴 笑脸 勇敢 小心 认真 聪明 可爱 漂亮
你好 谢谢 再见 请坐 请问 对不起 帮忙 告诉 知道 听话 看见 听见
汽车 火车 大船 小船 骑车 开车 走路 过河 河边 北京 公园
花园 幼儿园 松树 柳树 竹子 玉米 桃花 荷花 菊花 梅花 蘑菇
生日 礼物 照片 电话 电灯 冷水 热水 冰雪 帽子 纸包
捉迷藏 钓鱼 拔萝卜 小白兔 大灰狼 做游戏 找朋友 堆雪人
""".split()


@st.cache_data
def build_word_pool(characters, dictionary):
    known_chars = set(characters)
    common = dict.fromkeys(
        word for word in PRACTICE_WORDS
        if len(word) >= 2 and set(word) <= known_chars
    )
    complete = dict.fromkeys(
        entry["word"] for entry in dictionary
        if len(entry["word"]) >= 2 and set(entry["word"]) <= known_chars
    )
    complete.update(common)
    return list(complete)


st.title(tr("🔤 汉字随机显示器", "🔤 Chinese Reading Practice"))

try:
    text_list = load_data()
except (OSError, ValueError):
    st.error(tr("无法读取《四五快读》字表。", "Could not load the character list."))
    st.stop()

if not text_list:
    st.error(tr("字表没有可练习的汉字。", "The character list is empty."))
    st.stop()

try:
    words_data = load_json("words.json")
except (OSError, ValueError):
    st.warning(tr("无法读取词库。", "Could not load the word list."))
    words_data = []

try:
    english_meanings = load_json("english_meanings.json")
except (OSError, ValueError):
    st.warning(tr("英文释义暂时无法加载。", "English meanings could not be loaded."))
    english_meanings = {}

all_words = build_word_pool(text_list, words_data)
ordered_unique_chars = list(dict.fromkeys(text_list))
st.caption(tr(
    f"字表共 {len(text_list):,} 字，词库共 {len(all_words):,} 词。",
    f"{len(text_list):,} character positions · {len(all_words):,} words",
))

# 初始化状态
if 'current_text' not in st.session_state:
    st.session_state.current_text = ""
if 'start_time' not in st.session_state:
    st.session_state.start_time = None
if 'is_running' not in st.session_state:
    st.session_state.is_running = False
if 'interval' not in st.session_state:
    st.session_state.interval = 5.0

# 切换模式后保留各自的练习设置。
for setting in ("character_start", "character_end", "word_limit", "show_english_meaning"):
    if setting in st.session_state:
        st.session_state[setting] = st.session_state[setting]

practice_mode = st.radio(
    tr("练习模式", "Practice mode"),
    ["character", "word"],
    format_func=lambda mode: (
        tr("认字", "Characters") if mode == "character" else tr("认词", "Words")
    ),
    horizontal=True,
    disabled=not all_words,
    key="practice_mode",
)
word_mode = practice_mode == "word"
show_english = False

if word_mode:
    min_index = 1
    word_limits = [*range(100, len(text_list), 100), len(text_list)]
    max_index = st.selectbox(
        tr("认词范围", "Word practice range"),
        word_limits,
        format_func=lambda limit: (
            tr(f"全部 {limit} 字", f"All {limit} characters")
            if limit == len(text_list)
            else tr(f"前 {limit} 字", f"First {limit} characters")
        ),
        key="word_limit",
        help=tr(
            "从字表第 1 个字开始累计。词语中的每个字都必须出现在所选范围内。",
            "Start at position 1. Every character in a word must be in the selected range.",
        ),
    )
    show_english = st.checkbox(
        tr("显示英文释义", "Show English meanings"),
        value=True,
        key="show_english_meaning",
    )
else:
    col1, col2 = st.columns(2)

    with col1:
        min_index = st.number_input(
            tr("起始位置 (从第几个字开始)", "First character position"),
            min_value=1,
            max_value=len(text_list),
            value=1,
            step=1,
            key="character_start",
        )

    with col2:
        max_index = st.number_input(
            tr("结束位置 (到第几个字结束)", "Last character position"),
            min_value=1,
            max_value=len(text_list),
            value=min(100, len(text_list)),
            step=1,
            key="character_end",
        )

# 显示间隔设置
interval = st.slider(tr("显示间隔 (秒)", "Display interval (seconds)"),
                     min_value=1.0, max_value=10.0, value=5.0, step=0.5, key="display_interval")
st.session_state.interval = interval

# 验证输入范围
if min_index > max_index:
    st.error(tr("起始位置不能大于结束位置。", "The first position must be at or before the last."))
    st.stop()

if max_index > len(text_list):
    st.error(tr(f"结束位置不能超过 {len(text_list)}。", f"The last position cannot exceed {len(text_list)}."))
    st.stop()


range_chars = text_list[min_index - 1:max_index]
if not word_mode:
    valid_pool = range_chars
else:
    # 有些字在字表中出现多次，范围内有任意一次就可以使用。
    allowed_chars = set(range_chars)
    valid_pool = [word for word in all_words if set(word) <= allowed_chars]

if st.session_state.current_text not in valid_pool:
    st.session_state.current_text = ""

# 显示当前范围的预览
if not word_mode:
    st.info(tr(
        f"从第 {min_index} 到第 {max_index} 个字中随机抽取。",
        f"Practice characters from positions {min_index} to {max_index}.",
    ))
else:
    st.info(tr(
        f"字表前 {max_index} 字可以组成 {len(valid_pool):,} 个词，将从这些词中随机抽取。",
        f"{len(valid_pool):,} words use only the first {max_index} characters.",
    ))
    if not valid_pool:
        st.warning(tr("这一档没有可练习的词，请选更大的范围。", "No words match this range. Choose a larger one."))

if valid_pool:
    preview_count = min(5, len(valid_pool))
    preview_text = "、".join(valid_pool[:preview_count])
    if len(valid_pool) > 5:
        preview_text += "..."
    st.write(tr(f"预览：{preview_text}", f"Preview: {preview_text}"))

if word_mode and valid_pool:
    with st.expander(tr(f"查看当前词语池（{len(valid_pool):,} 词）", f"View word list ({len(valid_pool):,})")):
        pool_table = pd.DataFrame({tr("词语", "Word"): valid_pool})
        if show_english:
            pool_table[tr("英文释义", "English meaning")] = [
                english_meanings.get(word, "") for word in valid_pool
            ]
        st.dataframe(pool_table, hide_index=True, height=280)
        st.download_button(
            tr("下载词语池 CSV", "Download word list (CSV)"),
            pool_table.to_csv(index=False).encode("utf-8-sig"),
            file_name=tr(f"认词练习_前{max_index}字.csv", f"word-practice-first-{max_index}.csv"),
            mime="text/csv",
        )

# 控制按钮
col1, col2, col3, col4 = st.columns(4)

with col1:
    if st.button(tr("▶️ 开始显示", "▶️ Start"), key="start_practice", disabled=st.session_state.is_running or not valid_pool):
        st.session_state.start_time = time.time()
        st.session_state.is_running = True
        st.rerun()

with col2:
    if st.button(tr("⏸️ 暂停", "⏸️ Pause"), key="pause_practice", disabled=not st.session_state.is_running):
        st.session_state.is_running = False
        st.session_state.start_time = None

with col3:
    if st.button(tr("🔄 手动刷新", "🔄 Next"), key="next_practice", disabled=not valid_pool):
        st.session_state.current_text = random.choice(valid_pool)

def restart_display_timer():
    if st.session_state.is_running:
        st.session_state.start_time = time.time()


with col4:
    st.button(
        tr("🔊 朗读", "🔊 Pronounce"),
        key="speak_current",
        disabled=not st.session_state.current_text,
        on_click=restart_display_timer,
    )

# 在浏览器原始点击事件里朗读，保留浏览器要求的用户交互。
# 组件内容固定，自动刷新和重复朗读同一个字时无需重新加载脚本。
components.html(
    """
    <script>
    const app = window.parent;
    const doc = app.document;
    const events = new AbortController();
    let currentUtterance;
    const speakButton = ".st-key-speak_current button";

    function speakCurrentText() {
        const text = doc.getElementById("current-practice-text")?.textContent.trim();
        const status = doc.getElementById("pronunciation-status");
        if (!text || !status) return;

        const synth = app.speechSynthesis;
        if (!synth) {
            status.textContent = status.dataset.unsupported;
            return;
        }

        status.textContent = status.dataset.preparing;
        if (synth.speaking || synth.pending) synth.cancel();
        const utterance = new app.SpeechSynthesisUtterance(text);
        currentUtterance = utterance;
        utterance.lang = "zh-CN";
        utterance.rate = 0.5;
        utterance.onstart = () => {
            if (currentUtterance === utterance) status.textContent = status.dataset.playing;
        };
        utterance.onend = () => {
            if (currentUtterance === utterance) status.textContent = status.dataset.finished;
        };
        utterance.onerror = () => {
            if (currentUtterance === utterance) status.textContent = status.dataset.failed;
        };
        synth.speak(utterance);
    }

    doc.addEventListener("click", (event) => {
        if (event.target.closest?.(speakButton)) speakCurrentText();
    }, {capture: true, signal: events.signal});

    doc.addEventListener("keydown", (event) => {
        if (event.code !== "Space" || event.defaultPrevented || event.repeat ||
            event.altKey || event.ctrlKey || event.metaKey ||
            event.target.closest?.(
                "input, textarea, select, button, summary, a, [contenteditable], " +
                "[role=button], [role=slider], [role=grid], [role=combobox], [role=radio], [role=switch]"
            )) return;

        const button = doc.querySelector(speakButton);
        if (!button || button.disabled) return;
        event.preventDefault();

        // 保持可信的键盘交互，并复用按钮回调重置计时。
        button.click();
    }, {signal: events.signal});

    window.addEventListener("pagehide", () => events.abort(), {once: true});
    </script>
    """,
    height=0,
)

# 显示区域
display_container = st.container()

# 更新显示内容
if st.session_state.is_running and st.session_state.start_time is not None:
    current_time = time.time()
    elapsed_time = current_time - st.session_state.start_time

    if elapsed_time >= st.session_state.interval:
        if valid_pool:
            st.session_state.current_text = random.choice(valid_pool)

        st.session_state.start_time = current_time

# 根据文字长度自适应字号（词语比单字长，字号相应缩小）
_text_len = len(st.session_state.current_text)
if _text_len <= 1:
    _font_size = 200
elif _text_len == 2:
    _font_size = 140
elif _text_len == 3:
    _font_size = 100
else:
    _font_size = 80

# 显示当前文字
with display_container:
    if st.session_state.current_text:
        meaning = english_meanings.get(st.session_state.current_text, "") if show_english else ""
        hint = (
            f'<p id="english-meaning" lang="en" style="font-size: clamp(15px, 3vw, 20px); '
            f'line-height: 1.3; text-align: center; margin: 0; max-width: 38ch; '
            f'padding: 0 16px; color: #445168;">{escape(meaning)}</p>'
            if meaning else ""
        )
        # 创建居中的大字显示
        st.markdown(
            f"""
            <div style="
                display: flex;
                flex-direction: column;
                justify-content: center;
                align-items: center;
                position: relative;
                min-height: 300px;
                padding: 12px 0 32px;
                box-sizing: border-box;
                background-color: #f0f2f6;
                border-radius: 10px;
                margin: 20px 0;
            ">
                <p id="current-practice-text" style="
                    font-size: min({_font_size}px, {70 / max(1, _text_len):g}vw);
                    line-height: 1.15;
                    font-weight: bold;
                    margin: 0;
                    color: #1f1f1f;
                    text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
                ">{escape(st.session_state.current_text)}</p>
                {hint}
                <output id="pronunciation-status" role="status"
                    data-unsupported="{tr('当前浏览器不支持朗读', 'Speech is unavailable in this browser')}"
                    data-preparing="{tr('准备朗读…', 'Preparing audio…')}"
                    data-playing="{tr('正在朗读…', 'Speaking…')}"
                    data-finished="{tr('朗读完成', 'Pronunciation complete')}"
                    data-failed="{tr('朗读失败，请重试', 'Playback failed. Try again.')}"
                    style="position: absolute; bottom: 10px; color: #555; font-size: 14px;"></output>
            </div>
            """,
            unsafe_allow_html=True
        )

    else:
        st.markdown(
            f"""
            <div style="
                display: flex;
                justify-content: center;
                align-items: center;
                height: 300px;
                background-color: #f0f2f6;
                border-radius: 10px;
                margin: 20px 0;
                border: 2px dashed #ccc;
            ">
                <p style="font-size: 24px; color: #666; margin: 0;">{tr('点击「开始显示」开始练习', 'Select Start to begin')}</p>
            </div>
            """,
            unsafe_allow_html=True
        )

# 状态指示器
if st.session_state.is_running:
    st.success(tr("🟢 正在运行", "🟢 Playing"))
    # 自动刷新
    time.sleep(0.1)
    st.rerun()
else:
    st.info(tr("⏸️ 已暂停", "⏸️ Paused"))

with st.expander(tr("使用说明", "How to practise")):
    st.markdown(tr(
        """
        - **认字**：选择字表的起始和结束位置。
        - **认词**：按字表前 100 字、前 200 字等范围练习。词中的每个字都必须在所选范围内，可选择在词下方显示英文释义。
        - **开始显示**会按设定间隔随机抽取。点**手动刷新**可立即换一项。
        - 点击**朗读**或按**空格键**可以重复听普通话发音。自动播放时，朗读会重新计时。
        """,
        """
        - **Characters**: Choose the first and last positions in the chart.
        - **Words**: Practise words made from the first 100, first 200, or more characters. You can show or hide the English meaning below each word.
        - **Start** draws a random item at the chosen interval. **Next** draws one immediately.
        - Select **Pronounce** or press **Space** to hear the Mandarin pronunciation again. This resets the timer during autoplay.
        """,
    ))

# 显示完整的字符表格
st.markdown("---")
st.subheader(tr("📋 完整字符表", "📋 Character chart"))
st.write(tr("每个汉字下方是它在字表中的位置。", "The number below each character shows its position."))

if text_list:
    # 创建表格数据
    table_data = []
    for i in range(0, len(text_list), 20):
        row_chars = []
        row_numbers = []

        # 获取这一行的字符和编号
        for j in range(20):
            if i + j < len(text_list):
                row_chars.append(text_list[i + j])
                row_numbers.append(str(i + j + 1))  # 位置编号从1开始
            else:
                row_chars.append("")
                row_numbers.append("")

        # 添加字符行和编号行
        table_data.append(row_chars)
        table_data.append(row_numbers)

    # 创建DataFrame并显示
    columns = [f"第{i+1}列" for i in range(20)]
    df_display = pd.DataFrame(table_data, columns=columns)

    # 使用HTML表格显示，交替行颜色
    html_table = "<table style='width:100%; border-collapse: collapse; font-size: 14px;'>"

    for idx, row in df_display.iterrows():
        if idx % 2 == 0:  # 字符行
            html_table += f"<tr style='background-color: #f8f9fa; border: 1px solid #dee2e6;'>"
            for col in row:
                if col:  # 如果不为空
                    html_table += f"<td style='text-align: center; padding: 8px; font-size: 18px; font-weight: bold; border: 1px solid #dee2e6;'>{col}</td>"
                else:
                    html_table += f"<td style='text-align: center; padding: 8px; border: 1px solid #dee2e6;'></td>"
        else:  # 编号行
            html_table += f"<tr style='background-color: #e9ecef; border: 1px solid #dee2e6;'>"
            for col in row:
                if col:  # 如果不为空
                    html_table += f"<td style='text-align: center; padding: 4px; font-size: 12px; color: #6c757d; border: 1px solid #dee2e6;'>#{col}</td>"
                else:
                    html_table += f"<td style='text-align: center; padding: 4px; border: 1px solid #dee2e6;'></td>"
        html_table += "</tr>"

    html_table += "</table>"

    st.markdown(html_table, unsafe_allow_html=True)

    # 添加搜索功能
    st.markdown("---")
    st.subheader(tr("🔍 查找字符", "🔍 Find a character"))
    search_char = st.text_input(tr("输入要查找的字符", "Character to find"), placeholder=tr("例如：的", "e.g. 的"), key="character_search")

    if search_char:
        positions = []
        for i, char in enumerate(text_list):
            if char == search_char:
                positions.append(i + 1)  # 位置编号从1开始

        if positions:
            position_list = ", ".join(map(str, positions))
            st.success(tr(f"「{search_char}」的位置：{position_list}", f"“{search_char}” appears at: {position_list}"))
        else:
            st.warning(tr(f"未找到「{search_char}」。", f"“{search_char}” was not found."))

        if all_words and len(search_char) == 1:
            related_words = [word for word in all_words if search_char in word]
            if related_words:
                shown = related_words[:12]
                more = tr(f" 等共 {len(related_words):,} 个", f" ({len(related_words):,} total)") if len(related_words) > 12 else ""
                examples = tr("、", ", ").join(shown)
                st.write(tr(f"📚 词语举例：{examples}{more}", f"📚 Example words: {examples}{more}"))
else:
    st.error(tr("没有字符可显示。", "No characters to display."))

# 词语参考表：每个字对应的常用词语
if all_words:
    st.markdown("---")
    st.subheader(tr("📚 词语参考表", "📚 Word reference"))
    st.write(tr("按字表顺序列出每个字的常用词，最多 8 个。",
                "Up to eight common words for each character, in chart order."))

    words_by_char = {}
    for word in all_words:
        for ch in dict.fromkeys(word):  # 去重但保持顺序
            words_by_char.setdefault(ch, []).append(word)

    rows = []
    for ch in ordered_unique_chars:
        sample = words_by_char.get(ch, [])[:8]
        rows.append({
            tr("字", "Character"): ch,
            tr("词语示例", "Example words"): tr("、", ", ").join(sample) or tr("暂无组词", "No examples"),
        })

    df_words = pd.DataFrame(rows)
    st.dataframe(df_words, width="stretch", height=400)


st.caption(tr(
    "英文释义参考 [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict)，采用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 授权，并补充了短语译文。",
    "English meanings are adapted from [CC-CEDICT](https://www.mdbg.net/chinese/dictionary?page=cc-cedict) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)) with supplementary phrase translations.",
))
