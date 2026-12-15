from html import escape
import json
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import time
import random

# 设置页面配置
st.set_page_config(page_title="汉字随机显示器", layout="centered")

# 读取CSV文件
@st.cache_data
def load_data():
    try:
        df = pd.read_csv('fast45.csv', header=None)
        df = df.dropna()

        # 创建一个空列表来存储结果
        text_list = []
        # 遍历CSV文件的行，步长为2（即奇数行是字，偶数行是对应的数字）
        for i in range(0, len(df), 1):
            characters = df.iloc[i].tolist()     # 获取奇数行的字符
            for j in characters:
                if pd.notna(j):  # 确保不是NaN值
                    text_list.append(str(j))
        return text_list
    except FileNotFoundError:
        st.error("找不到 'fast45.csv' 文件，请确保文件在当前目录中")
        return []
    except Exception as e:
        st.error(f"读取文件时出错: {e}")
        return []

# 读取词语数据（每个词只由 fast45.csv 中的字组成）
@st.cache_data
def load_words():
    try:
        with open('words.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return []
    except Exception as e:
        st.warning(f"读取词语数据时出错: {e}")
        return []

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


# 加载数据
text_list = load_data()
words_data = load_words()
all_words = build_word_pool(text_list, words_data)

if not text_list:
    st.stop()

# 按首次出现顺序去重的字符列表（用于词语参考表）
_seen = set()
ordered_unique_chars = []
for _ch in text_list:
    if _ch not in _seen:
        _seen.add(_ch)
        ordered_unique_chars.append(_ch)

# 页面标题
st.title("🔤 汉字随机显示器")

# 显示数据加载信息
if text_list:
    st.success(f"✅ 成功读取 {len(text_list)} 个字符")

    # 显示前10个字符作为示例
    if len(text_list) >= 10:
        sample_chars = "、".join(text_list[:10])
        st.write(f"📋 前10个字符示例: {sample_chars}...")
    else:
        sample_chars = "、".join(text_list)
        st.write(f"📋 所有字符: {sample_chars}")
else:
    st.error("❌ 未能读取到任何字符")

if all_words:
    st.caption(f"📚 全部词库共 {len(all_words):,} 个词")

# 初始化状态
if 'current_text' not in st.session_state:
    st.session_state.current_text = ""
if 'start_time' not in st.session_state:
    st.session_state.start_time = None
if 'is_running' not in st.session_state:
    st.session_state.is_running = False
if 'interval' not in st.session_state:
    st.session_state.interval = 5.0

# 独立保留两个模式的范围，切换回来时可以继续练习。
for range_key in ("character_start", "character_end", "word_limit"):
    if range_key in st.session_state:
        st.session_state[range_key] = st.session_state[range_key]

mode_label = st.radio(
    "练习模式",
    ["认字", "认词"],
    horizontal=True,
    disabled=not all_words,
)
word_mode = mode_label == "认词"

if word_mode:
    min_index = 1
    word_limits = [*range(100, len(text_list), 100), len(text_list)]
    max_index = st.selectbox(
        "认词范围",
        word_limits,
        format_func=lambda limit: (
            f"全部 {limit} 字" if limit == len(text_list) else f"前 {limit} 字"
        ),
        key="word_limit",
        help="从字表第 1 个字开始累计。词语中的每个字都必须出现在所选范围内。",
    )
else:
    col1, col2 = st.columns(2)

    with col1:
        min_index = st.number_input(
            "起始位置 (从第几个字开始)",
            min_value=1,
            max_value=len(text_list),
            value=1,
            step=1,
            key="character_start",
        )

    with col2:
        max_index = st.number_input(
            "结束位置 (到第几个字结束)",
            min_value=1,
            max_value=len(text_list),
            value=min(100, len(text_list)),
            step=1,
            key="character_end",
        )

# 显示间隔设置
interval = st.slider("显示间隔 (秒)", min_value=1.0, max_value=10.0, value=5.0, step=0.5)
st.session_state.interval = interval

# 验证输入范围
if min_index > max_index:
    st.error("⚠️ 起始位置不能大于结束位置！")
    st.stop()

if max_index > len(text_list):
    st.error(f"⚠️ 结束位置不能大于总字符数 ({len(text_list)})！")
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
    st.info(f"将从第 {min_index} 个字到第 {max_index} 个字中随机选择显示 (共 {max_index - min_index + 1} 个字)")
else:
    st.info(f"字表前 {max_index} 字可以组成 {len(valid_pool):,} 个词，将从这些词中随机抽取。")
    if not valid_pool:
        st.warning("⚠️ 当前范围内的字还不能组成任何词语，请选更大的范围")

if valid_pool:
    preview_count = min(5, len(valid_pool))
    preview_text = "、".join(valid_pool[:preview_count])
    if len(valid_pool) > 5:
        preview_text += "..."
    st.write(f"预览: {preview_text}")

if word_mode and valid_pool:
    with st.expander(f"查看当前词语池（{len(valid_pool)} 词）"):
        pool_table = pd.DataFrame({"词语": valid_pool})
        st.dataframe(pool_table, hide_index=True, height=280)
        st.download_button(
            "下载词语池 CSV",
            pool_table.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"认词练习_前{max_index}字.csv",
            mime="text/csv",
        )

# 控制按钮
col1, col2, col3, col4 = st.columns(4)

with col1:
    if st.button("▶️ 开始显示", disabled=st.session_state.is_running or not valid_pool):
        st.session_state.start_time = time.time()
        st.session_state.is_running = True
        st.rerun()

with col2:
    if st.button("⏸️ 暂停", disabled=not st.session_state.is_running):
        st.session_state.is_running = False
        st.session_state.start_time = None

with col3:
    if st.button("🔄 手动刷新", disabled=not valid_pool):
        st.session_state.current_text = random.choice(valid_pool)

def restart_display_timer():
    if st.session_state.is_running:
        st.session_state.start_time = time.time()


with col4:
    st.button(
        "🔊 朗读",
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
            status.textContent = "当前浏览器不支持朗读";
            return;
        }

        status.textContent = "准备朗读…";
        if (synth.speaking || synth.pending) synth.cancel();
        const utterance = new app.SpeechSynthesisUtterance(text);
        currentUtterance = utterance;
        utterance.lang = "zh-CN";
        utterance.rate = 0.5;
        utterance.onstart = () => {
            if (currentUtterance === utterance) status.textContent = "正在朗读…";
        };
        utterance.onend = () => {
            if (currentUtterance === utterance) status.textContent = "朗读完成";
        };
        utterance.onerror = () => {
            if (currentUtterance === utterance) status.textContent = "朗读失败，请重试";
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
        # 创建居中的大字显示
        st.markdown(
            f"""
            <div style="
                display: flex;
                justify-content: center;
                align-items: center;
                position: relative;
                height: 300px;
                background-color: #f0f2f6;
                border-radius: 10px;
                margin: 20px 0;
            ">
                <p id="current-practice-text" style="
                    font-size: {_font_size}px;
                    font-weight: bold;
                    margin: 0;
                    color: #1f1f1f;
                    text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
                ">{escape(st.session_state.current_text)}</p>
                <output id="pronunciation-status" role="status"
                    style="position: absolute; bottom: 10px; color: #555; font-size: 14px;"></output>
            </div>
            """,
            unsafe_allow_html=True
        )

    else:
        st.markdown(
            """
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
                <p style="font-size: 24px; color: #666; margin: 0;">点击"开始显示"按钮开始</p>
            </div>
            """,
            unsafe_allow_html=True
        )

# 状态指示器
if st.session_state.is_running:
    st.success("🟢 正在运行中...")
    # 自动刷新
    time.sleep(0.1)
    st.rerun()
else:
    st.info("⏸️ 已暂停")

# 添加说明
with st.expander("使用说明"):
    st.write("""
    1. **认字**：输入起始和结束位置，从这个范围随机抽字。
    2. **认词**：选择字表前 100 字、前 200 字等累计范围。词库中每个字都在这个范围内的词都会纳入练习。
    3. **调整间隔**: 使用滑块设置每次显示的时间间隔
    4. **开始显示**: 点击"开始显示"按钮开始自动随机显示
    5. **暂停**: 点击"暂停"按钮停止自动显示
    6. **手动刷新**: 点击"手动刷新"立即显示一个新的随机字符/词语
    7. **🔊 朗读**: 点击"朗读"按钮或按下**空格键**朗读当前内容
       - 朗读速度已调慢，便于学习
       - 朗读后会重新开始计时（如果正在自动显示）

    **注意**:
    - 位置编号从1开始计算，程序会自动转换为正确的数组索引
    - 词语库中的所有词语都只使用本表中的汉字组成，不会出现表外的字
    - 语音功能需要浏览器支持，建议使用Chrome或Edge浏览器
    - 按空格键可以快速朗读当前字符/词语
    """)

# 显示完整的字符表格
st.markdown("---")
st.subheader("📋 完整字符表")
st.write("以下是所有字符及其对应的位置编号，每行显示20个字符：")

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
    st.subheader("🔍 查找字符")
    search_char = st.text_input("输入要查找的字符：", placeholder="例如：的")

    if search_char:
        positions = []
        for i, char in enumerate(text_list):
            if char == search_char:
                positions.append(i + 1)  # 位置编号从1开始

        if positions:
            st.success(f"找到字符 '{search_char}' 在以下位置：{', '.join(map(str, positions))}")
        else:
            st.warning(f"未找到字符 '{search_char}'")

        if all_words and len(search_char) == 1:
            related_words = [word for word in all_words if search_char in word]
            if related_words:
                shown = related_words[:12]
                more = f" 等共 {len(related_words)} 个" if len(related_words) > 12 else ""
                st.write(f"📚 含有该字的词语举例：{'、'.join(shown)}{more}")
else:
    st.error("没有字符数据可显示")

# 词语参考表：每个字对应的常用词语
if all_words:
    st.markdown("---")
    st.subheader("📚 词语参考表")
    st.write(f"共收录 {len(all_words)} 个词语，全部仅由本表中的汉字组成。下表按字出现顺序列出每个字最常见的词语（最多8个）：")

    words_by_char = {}
    for word in all_words:
        for ch in dict.fromkeys(word):  # 去重但保持顺序
            words_by_char.setdefault(ch, []).append(word)

    rows = []
    for ch in ordered_unique_chars:
        sample = words_by_char.get(ch, [])[:8]
        rows.append({"字": ch, "词语示例": "、".join(sample) if sample else "（暂无组词）"})

    df_words = pd.DataFrame(rows)
    st.dataframe(df_words, use_container_width=True, height=400)
