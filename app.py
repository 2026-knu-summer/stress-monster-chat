import streamlit as st
import time
import calendar
from datetime import date, timedelta
from dotenv import load_dotenv

from phase_2.rag_chatbot import (
    ask, get_current_monster, get_tone_instructions, QUESTS, MONSTERS,
)

load_dotenv()
st.set_page_config(page_title="MindQuest", page_icon="🐉", layout="wide")

# ============================================================
# CSS
# ============================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Gowun+Dodum&family=Noto+Sans+KR:wght@400;600&display=swap');
* { font-family: 'Noto Sans KR', sans-serif !important; }

.stApp {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 30%, #f093fb 70%, #fbc2eb 100%);
    background-attachment: fixed;
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1a1a2e 0%, #16213e 60%, #0f3460 100%);
    border-right: 2px solid #764ba2;
}
[data-testid="stSidebar"] * { color: #e2e8f0 !important; }
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3 {
    color: #f0abfc !important;
}

h1,h2,h3 { font-family: 'Gowun Dodum', sans-serif !important; color: #1e1b4b !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<style>
.stButton > button {
    background: linear-gradient(135deg, #a855f7 0%, #6366f1 100%);
    color: white; border: none; border-radius: 12px;
    font-weight: 600; transition: all 0.2s;
    box-shadow: 0 4px 14px rgba(139,92,246,0.3);
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(139,92,246,0.5);
}
[data-testid="stChatMessage"] {
    background: rgba(255,255,255,0.92) !important;
    border: 1px solid rgba(139,92,246,0.2);
    border-radius: 14px;
    backdrop-filter: blur(8px);
}
[data-testid="stMetric"] {
    background: rgba(255,255,255,0.15);
    border-radius: 10px; padding: 8px;
    border: 1px solid rgba(255,255,255,0.2);
    backdrop-filter: blur(4px);
}
[data-testid="stAlert"] { border-radius: 10px; }
.stTabs [data-baseweb="tab-list"] {
    background: rgba(255,255,255,0.7);
    border-radius: 12px;
    padding: 4px;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 8px;
    font-weight: 600;
}
.stProgress > div > div { border-radius: 10px; }
.cal-grid { display: grid; grid-template-columns: repeat(7,1fr); gap: 3px; text-align: center; font-size: 0.8rem; }
.cal-grid .ch { font-weight: 700; color: #7c3aed; padding: 4px; }
.cal-grid .cd { padding: 6px 2px; border-radius: 8px; background: rgba(255,255,255,0.7); border: 1px solid rgba(139,92,246,0.15); min-height: 38px; }
.cal-grid .cd.wrote { background: rgba(167,139,250,0.3); border-color: #a78bfa; }
.cal-grid .cd.today { border: 2px solid #7c3aed; background: rgba(124,58,237,0.1); }
</style>
""", unsafe_allow_html=True)

st.title("🐉 MindQuest")
st.caption("감정을 관리하고, 몬스터를 사냥하자.")

# ============================================================
# 세션 초기화
# ============================================================
if "messages" not in st.session_state: st.session_state.messages = []
if "stats" not in st.session_state:
    st.session_state.stats = {"stress":50,"hp":100,"max_hp":100,"level":1,"exp":0,"defense":10,"attack":10}
if "monster_hp" not in st.session_state:
    st.session_state.monster_hp = get_current_monster(50)["hp"]
if "defeated_monsters" not in st.session_state: st.session_state.defeated_monsters = 0
if "diary" not in st.session_state: st.session_state.diary = {}
if "mood_history" not in st.session_state: st.session_state.mood_history = {}
if "water_count" not in st.session_state: st.session_state.water_count = 0
if "water_date" not in st.session_state: st.session_state.water_date = str(date.today())

# ============================================================
# 유틸
# ============================================================
def atk_bonus(atk): return max(0, (atk - 10) // 2)
def def_bonus(dfn): return max(0, (dfn - 10) // 3)
def mood_emoji(m): return {1:"😢",2:"😟",3:"😐",4:"🙂",5:"😄"}.get(m,"😐")

def today_mood():
    return st.session_state.mood_history.get(str(date.today()), 3)

def get_water_goal(mood):
    """기분이 안 좋을수록 더 많이 마시도록"""
    if mood <= 2: return 10
    if mood <= 3: return 8
    return 6

def get_food_recommendation(mood):
    if mood <= 2:
        return {
            "title": "😢 기분이 많이 안 좋은 날 — 세로토닌 부스트 식단",
            "meals": [
                "**아침**: 바나나 오트밀 + 호두 + 따뜻한 우유",
                "**점심**: 연어 덮밥 + 시금치 된장국",
                "**간식**: 다크초콜릿 2조각 + 캐모마일 티",
                "**저녁**: 두부 스테이크 + 아보카도 샐러드",
            ],
            "tip": "트립토판(바나나,우유) + 오메가3(연어) + 마그네슘(견과류)에 집중하세요."
        }
    elif mood <= 3:
        return {
            "title": "😐 보통인 날 — 균형 유지 식단",
            "meals": [
                "**아침**: 그릭요거트 + 베리 + 그래놀라",
                "**점심**: 닭가슴살 + 현미밥 + 채소",
                "**간식**: 견과류 한 줌 + 녹차",
                "**저녁**: 고등어 구이 + 나물 반찬",
            ],
            "tip": "규칙적 식사로 혈당 안정을 유지하세요."
        }
    else:
        return {
            "title": "😄 기분 좋은 날 — 에너지 유지 식단",
            "meals": [
                "**아침**: 토스트 + 계란 + 과일",
                "**점심**: 좋아하는 메뉴 마음껏!",
                "**간식**: 과일 스무디",
                "**저녁**: 가볍게 샐러드 or 국수",
            ],
            "tip": "기분 좋은 날에도 물은 꼭 챙기세요!"
        }

def get_music_recommendation(mood):
    if mood <= 2:
        return [
            ("🌧️ 빗소리 + 피아노 (마음 진정)", "https://www.youtube.com/embed/q76bMs-NwRk"),
            ("🌙 수면 유도 음악", "https://www.youtube.com/embed/1ZYbU82GVz4"),
        ]
    elif mood <= 3:
        return [
            ("🎹 로파이 힙합 (집중 & 안정)", "https://www.youtube.com/embed/jfKfPfyJRdk"),
            ("🌿 자연 소리", "https://www.youtube.com/embed/eKFTSSKCzWA"),
        ]
    else:
        return [
            ("☀️ 기분 좋은 날 플레이리스트", "https://www.youtube.com/embed/dQw4w9WgXcQ"),
            ("🎵 신나는 BGM", "https://www.youtube.com/embed/y6120QOlsfU"),
        ]

def render_calendar(year, month, diary, mood_history):
    cal = calendar.monthcalendar(year, month)
    html = f'<div class="cal-grid">'
    for dn in ["월","화","수","목","금","토","일"]:
        html += f'<div class="ch">{dn}</div>'
    for week in cal:
        for day in week:
            if day == 0:
                html += '<div class="cd" style="border:none;background:transparent;"></div>'
            else:
                ds = f"{year}-{month:02d}-{day:02d}"
                cls = "cd"
                if ds in diary: cls += " wrote"
                if date(year, month, day) == date.today(): cls += " today"
                me = mood_emoji(mood_history.get(ds, 0)) if ds in mood_history else ""
                html += f'<div class="{cls}">{day}<br><small>{me}</small></div>'
    html += '</div>'
    return html

def get_30day_summary(mood_history):
    today_d = date.today()
    data = {str(today_d - timedelta(days=i)): mood_history.get(str(today_d - timedelta(days=i)))
            for i in range(30) if str(today_d - timedelta(days=i)) in mood_history}
    if not data: return None
    vals = list(data.values())
    return {"avg": round(sum(vals)/len(vals),1), "days": len(data),
            "low": sum(1 for v in vals if v<=2), "high": sum(1 for v in vals if v>=4)}

# ============================================================
# 사이드바
# ============================================================
with st.sidebar:
    stats = st.session_state.stats
    st.markdown(f"## ⭐ Lv.{stats['level']} 모험가")
    exp_n = stats["level"] * 30
    st.progress(min(stats["exp"]/max(exp_n,1),1.0), text=f"EXP {stats['exp']}/{exp_n}")
    st.progress(stats["hp"]/max(stats["max_hp"],1), text=f"❤️ {stats['hp']}/{stats['max_hp']}")
    si = "🟢" if stats["stress"]<=30 else "🟡" if stats["stress"]<=60 else "🔴"
    st.progress(stats["stress"]/100, text=f"{si} 스트레스 {stats['stress']}/100")
    c1,c2 = st.columns(2)
    c1.metric("⚡의지",stats['attack']); c2.metric("🛡️회복",stats['defense'])
    st.metric("🏆처치", st.session_state.defeated_monsters)

    st.markdown("---")
    monster = get_current_monster(stats["stress"])
    st.markdown(f"### {monster['emoji']} {monster['name']}")
    st.caption(monster['description'])
    mhp = st.session_state.monster_hp
    st.progress(max(mhp/max(monster["hp"],1),0.0), text=f"HP {mhp}/{monster['hp']}")

    st.markdown("---")
    new_s = st.slider("스트레스 조절",0,100,stats["stress"],key="ss",label_visibility="collapsed")
    if new_s != stats["stress"]:
        ol = "low" if stats["stress"]<=30 else "medium" if stats["stress"]<=60 else "high"
        stats["stress"] = new_s
        nl = "low" if new_s<=30 else "medium" if new_s<=60 else "high"
        if ol!=nl: st.session_state.monster_hp = get_current_monster(new_s)["hp"]

    st.markdown("---")
    st.markdown("### 🎭 오늘 기분")
    tm = st.session_state.mood_history.get(str(date.today()),3)
    mv = st.select_slider("",options=[1,2,3,4,5],value=tm,
        format_func=lambda x:f"{mood_emoji(x)} {x}점",key="ms")
    st.session_state.mood_history[str(date.today())] = mv

# ============================================================
# 채팅 표시
# ============================================================
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg["role"]=="assistant":
            if msg.get("monster_dialogue"):
                mi=msg.get("monster_info",{})
                st.info(f"{mi.get('emoji','👾')} **{mi.get('name','')}**: {msg['monster_dialogue']}")
            if msg.get("quest_effect"):
                st.success(msg["quest_effect"])

# ============================================================
# 탭 (깔끔하게 5개로 정리)
# ============================================================
st.markdown("---")
tab_quest, tab_care, tab_diary, tab_analysis = st.tabs([
    "⚡ 퀘스트", "💚 오늘의 케어", "📝 일기", "📊 분석 & 멘토"
])

with tab_quest:
    # 퀘스트 상세 화면 관리
    if "quest_view" not in st.session_state:
        st.session_state.quest_view = None

    if st.session_state.quest_view is None:
        # 메인: 퀘스트 목록
        cols = st.columns(3)
        for i,(name,quest) in enumerate(QUESTS.items()):
            with cols[i%3]:
                bonus = atk_bonus(stats['attack'])
                if st.button(f"{quest['emoji']} {name}\n`{quest['damage']+bonus}dmg`",
                             key=f"btn_{name}", use_container_width=True):
                    st.session_state.quest_view = name
                    st.rerun()
    else:
        # 상세 화면
        qname = st.session_state.quest_view
        qdata = QUESTS[qname]
        if st.button("← 퀘스트 목록으로", key="btn_back"):
            st.session_state.quest_view = None
            st.rerun()

        st.markdown(f"## {qdata['emoji']} {qname} 퀘스트")
        bonus = atk_bonus(stats['attack'])
        st.caption(f"💥 데미지 {qdata['damage']}+{bonus} | ⭐ EXP +{qdata['exp']}")
        st.markdown("---")

        if qname == "산책":
            st.markdown("""
**산책할 때 해볼 것:**
- 🎧 좋아하는 음악/팟캐스트 들으면서 걷기
- 📸 예쁜 풍경 사진 한 장 찍기
- 🌳 5가지 색깔 찾기 (빨/주/노/초/파 순서대로 주변에서 찾기)
- 🐕 동네 강아지/고양이 관찰하기
- 🧠 걷는 동안 생각 정리하기
            """)
            st.markdown("#### 🗺️ 주변 산책로 찾기")
            st.link_button("🗺️ 네이버 지도 '산책로'", "https://map.naver.com/v5/search/%EC%82%B0%EC%B1%85%EB%A1%9C", use_container_width=True)
            st.link_button("🗺️ 카카오맵 '산책로'", "https://map.kakao.com/?q=%EC%82%B0%EC%B1%85%EB%A1%9C", use_container_width=True)
            st.link_button("🌲 두루누비 걷기여행길", "https://www.durunubi.kr/", use_container_width=True)
            st.markdown("---")
            st.markdown("#### ⏱️ 10분 산책 타이머")
            if st.button("▶️ 타이머 시작", key="btn_walk_go"):
                bar=st.progress(0); txt=st.empty()
                for s in range(600):
                    txt.markdown(f"🚶 {s//60}분 {s%60}초 / 10분")
                    bar.progress((s+1)/600); time.sleep(1)
                txt.markdown("✅ 산책 완료!")
                st.session_state["_pending_quest"] = "산책 퀘스트를 수행했어!"
            if st.button("✅ 산책 다녀왔어! (직접 완료)", key="btn_walk_done", use_container_width=True):
                st.session_state["_pending_quest"] = "산책 퀘스트를 수행했어!"
                st.session_state.quest_view = None; st.rerun()

        elif qname == "심호흡":
            st.markdown("""
**4-7-8 호흡법:**
1. 코로 **4초** 동안 들이쉬기
2. **7초** 동안 숨 참기
3. 입으로 **8초** 동안 천천히 내쉬기
4. 3회 반복 (총 약 1분)

> 💡 부교감신경을 자극해서 긴장을 즉시 풀어줍니다.
            """)
            if st.button("▶️ 호흡 타이머 시작", key="btn_breath_go"):
                bar=st.progress(0); txt=st.empty()
                for cycle in range(3):
                    for s in range(4):
                        txt.markdown(f"### 🫁 들이쉬기 ({s+1}/4초) — {cycle+1}회차")
                        bar.progress((cycle*19+s)/57); time.sleep(1)
                    for s in range(7):
                        txt.markdown(f"### ⏸️ 참기 ({s+1}/7초) — {cycle+1}회차")
                        bar.progress((cycle*19+4+s)/57); time.sleep(1)
                    for s in range(8):
                        txt.markdown(f"### 💨 내쉬기 ({s+1}/8초) — {cycle+1}회차")
                        bar.progress((cycle*19+11+s)/57); time.sleep(1)
                bar.progress(1.0); txt.markdown("### ✅ 호흡 완료!")
                st.session_state["_pending_quest"] = "심호흡 퀘스트를 수행했어!"
            if st.button("✅ 심호흡 했어! (직접 완료)", key="btn_breath_done", use_container_width=True):
                st.session_state["_pending_quest"] = "심호흡 퀘스트를 수행했어!"
                st.session_state.quest_view = None; st.rerun()

        elif qname == "스트레칭":
            st.markdown("""
**5분 스트레칭 루틴 (30초씩):**

| # | 동작 | 설명 |
|---|------|------|
| 1 | 🙆 목 | 좌우로 천천히 기울이기 |
| 2 | 🤷 어깨 | 귀까지 올렸다가 탁 떨구기 x5 |
| 3 | 🙋 팔 | 위로 쭉 뻗고 좌우 기울이기 |
| 4 | 🔄 허리 | 앉은 채 상체 좌우 돌리기 |
| 5 | 🦵 다리 | 한쪽 다리 뻗고 발끝 당기기 |
| 6 | 👐 손목 | 돌리고 꺾어 스트레칭 |
| 7 | 🧎 전신 | 일어서서 기지개 |
            """)
            if st.button("⏱️ 30초 타이머", key="btn_str_timer"):
                bar=st.progress(0); txt=st.empty()
                for s in range(30):
                    txt.markdown(f"⏱️ {30-s}초 남음...")
                    bar.progress((s+1)/30); time.sleep(1)
                txt.markdown("✅ 동작 완료! 다음 동작으로!")
            if st.button("✅ 스트레칭 했어! (직접 완료)", key="btn_str_done", use_container_width=True):
                st.session_state["_pending_quest"] = "스트레칭 퀘스트를 수행했어!"
                st.session_state.quest_view = None; st.rerun()

        elif qname == "물마시기":
            st.markdown("물 마시기는 **💚 오늘의 케어 > 💧 물** 탭에서 트래킹하세요!")
            if st.button("✅ 물 마셨어! (직접 완료)", key="btn_water_done", use_container_width=True):
                st.session_state["_pending_quest"] = "물마시기 퀘스트를 수행했어!"
                st.session_state.quest_view = None; st.rerun()

        elif qname == "음악감상":
            st.markdown("음악은 **💚 오늘의 케어 > 🎵 음악** 탭에서 들을 수 있어요!")
            if st.button("✅ 음악 들었어! (직접 완료)", key="btn_mus_done", use_container_width=True):
                st.session_state["_pending_quest"] = "음악감상 퀘스트를 수행했어!"
                st.session_state.quest_view = None; st.rerun()

        elif qname == "일기쓰기":
            st.markdown("일기는 **📝 일기** 탭에서 작성할 수 있어요!")
            if st.button("✅ 일기 썼어! (직접 완료)", key="btn_diary_done", use_container_width=True):
                st.session_state["_pending_quest"] = "일기쓰기 퀘스트를 수행했어!"
                st.session_state.quest_view = None; st.rerun()

with tab_care:
    mood = today_mood()
    st.markdown(f"### 오늘의 기분: {mood_emoji(mood)} ({mood}점)")
    st.markdown("기분에 맞춘 오늘의 추천이에요.")

    care1, care2, care3 = st.tabs(["💧 물", "🥗 식단", "🎵 음악"])

    with care1:
        if st.session_state.water_date != str(date.today()):
            st.session_state.water_count = 0
            st.session_state.water_date = str(date.today())
        goal = get_water_goal(mood)
        cups = st.session_state.water_count
        st.markdown(f"**오늘 목표: {goal}잔** ({'기분이 안 좋을 때는 더 챙겨야 해요' if mood<=2 else '적당히 유지!'})")
        st.progress(min(cups/goal,1.0), text=f"{'💧'*cups} {cups}/{goal}잔")
        c1,c2 = st.columns(2)
        with c1:
            if st.button("💧 +1잔",key="bw",use_container_width=True):
                st.session_state.water_count += 1
                if st.session_state.water_count >= goal:
                    st.session_state["_pending_quest"] = "물마시기 퀘스트를 수행했어!"
                    st.success("🎉 목표 달성!")
        with c2:
            if st.button("↩️ 리셋",key="bwr",use_container_width=True):
                st.session_state.water_count = 0

    with care2:
        food = get_food_recommendation(mood)
        st.markdown(f"#### {food['title']}")
        for meal in food['meals']:
            st.markdown(f"- {meal}")
        st.info(f"💡 {food['tip']}")

    with care3:
        music_list = get_music_recommendation(mood)
        for title, url in music_list:
            st.markdown(f"**{title}**")
            st.markdown(f'<iframe width="100%" height="160" src="{url}" frameborder="0" allowfullscreen></iframe>', unsafe_allow_html=True)
        if st.button("🎵 음악 들었어!",key="bm",use_container_width=True):
            st.session_state["_pending_quest"] = "음악감상 퀘스트를 수행했어!"

with tab_diary:
    st.markdown("#### 📝 감정 일기")
    st.caption("과거 날짜를 선택해서 못 적은 일기를 추가하거나, 이전 기록을 볼 수 있어요.")

    sel = st.date_input("날짜 선택", value=date.today(), key="dd")
    dkey = str(sel)
    existing = st.session_state.diary.get(dkey, {})

    txt = st.text_area("일기 내용", value=existing.get("text",""), height=130,
        placeholder="오늘(또는 그날) 있었던 일, 느낀 감정을 자유롭게...", key="di")
    dm = st.select_slider("그날의 기분", options=[1,2,3,4,5],
        value=existing.get("mood",3), format_func=lambda x:f"{mood_emoji(x)} {x}점", key="dm")

    if st.button("💾 저장", key="bs", use_container_width=True):
        if txt.strip():
            st.session_state.diary[dkey] = {"text":txt.strip(),"mood":dm}
            st.session_state.mood_history[dkey] = dm
            st.success(f"✅ {dkey} 저장 완료!")
            if dkey == str(date.today()):
                st.session_state["_pending_quest"] = "일기쓰기 퀘스트를 수행했어!"
        else:
            st.warning("내용을 입력해주세요.")

    # 달력
    st.markdown("---")
    now = date.today()
    col_prev, col_title, col_next = st.columns([1,3,1])
    if "cal_month" not in st.session_state:
        st.session_state.cal_month = now.month
        st.session_state.cal_year = now.year
    with col_prev:
        if st.button("◀", key="cp"):
            if st.session_state.cal_month == 1:
                st.session_state.cal_month = 12; st.session_state.cal_year -= 1
            else:
                st.session_state.cal_month -= 1
    with col_title:
        st.markdown(f"### {st.session_state.cal_year}년 {st.session_state.cal_month}월")
    with col_next:
        if st.button("▶", key="cn"):
            if st.session_state.cal_month == 12:
                st.session_state.cal_month = 1; st.session_state.cal_year += 1
            else:
                st.session_state.cal_month += 1

    html = render_calendar(st.session_state.cal_year, st.session_state.cal_month,
                           st.session_state.diary, st.session_state.mood_history)
    st.markdown(html, unsafe_allow_html=True)
    st.caption("초록 = 일기 작성됨 | 테두리 = 오늘")

    # 최근 일기 펼쳐보기
    st.markdown("---")
    st.markdown("#### 📖 지난 일기 보기")
    if st.session_state.diary:
        for d in sorted(st.session_state.diary.keys(), reverse=True)[:15]:
            entry = st.session_state.diary[d]
            with st.expander(f"{mood_emoji(entry.get('mood',3))} {d}"):
                st.markdown(entry.get("text",""))
                st.caption(f"기분: {mood_emoji(entry.get('mood',3))} {entry.get('mood',3)}점")
    else:
        st.caption("아직 작성한 일기가 없어요.")

with tab_analysis:
    st.markdown("#### 📊 30일 기분 분석")
    summary = get_30day_summary(st.session_state.mood_history)
    if not summary:
        st.info("사이드바에서 매일 기분을 기록하면 분석 결과를 볼 수 있어요!")
    else:
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("평균",f"{summary['avg']}/5")
        c2.metric("기록일",f"{summary['days']}일")
        c3.metric("좋은날",f"{summary['high']}일")
        c4.metric("힘든날",f"{summary['low']}일")

        # 그래프
        mood_dates = sorted([d for d in st.session_state.mood_history.keys()
                            if date.today()-timedelta(days=30) <= date.fromisoformat(d) <= date.today()])
        if mood_dates:
            import pandas as pd
            df = pd.DataFrame({"날짜":mood_dates,
                              "기분":[st.session_state.mood_history[d] for d in mood_dates]})
            st.line_chart(df.set_index("날짜"))

    st.markdown("---")
    st.markdown("#### 🧙 AI 멘토링")
    st.caption("최근 기분 데이터와 일기를 분석해서 맞춤 조언을 드려요.")
    if st.button("🔮 맞춤 조언 받기", key="bmentor", use_container_width=True):
        if not summary:
            st.warning("기분 기록이 필요해요! 사이드바에서 기분 점수를 먼저 남겨주세요.")
        else:
            with st.spinner("분석 중..."):
                prompt = (
                    f"최근 {summary['days']}일간 기분 평균 {summary['avg']}/5, "
                    f"좋은 날 {summary['high']}일, 힘든 날 {summary['low']}일. "
                )
                if st.session_state.diary:
                    recent = sorted(st.session_state.diary.keys(),reverse=True)[:5]
                    snippets = [f"{d}: {st.session_state.diary[d].get('text','')[:60]}" for d in recent]
                    prompt += f"최근 일기: {' / '.join(snippets)}. "
                prompt += (
                    "이 정보를 바탕으로: "
                    "1) 내가 지금 어떤 상태인지 솔직하게 분석해줘 "
                    "2) 문제가 뭔지 짚어줘 "
                    "3) 구체적으로 뭘 하면 좋을지 알려줘 "
                    "멘토처럼 따뜻하지만 솔직하게 말해줘."
                )
                ms = dict(st.session_state.stats); ms["monster_hp"]=st.session_state.monster_hp
                r = ask(prompt, ms)
                st.markdown(r["answer"])

# ============================================================
# 채팅
# ============================================================
user_input = st.chat_input("기분을 말해봐, 또는 퀘스트 이름을 입력해!")

if not user_input and st.session_state.get("_pending_quest"):
    user_input = st.session_state.pop("_pending_quest")

if user_input:
    st.session_state.messages.append({"role":"user","content":user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("..."):
            cs = dict(st.session_state.stats); cs["monster_hp"]=st.session_state.monster_hp
            result = ask(user_input, cs)

        qe = ""
        if result["quest_result"]:
            q = result["quest_result"]; qd = q["data"]
            ab = atk_bonus(st.session_state.stats["attack"])
            dmg = qd["damage"] + ab; exp = qd["exp"]
            st.session_state.monster_hp = max(0, st.session_state.monster_hp - dmg)
            sr = dmg//2
            st.session_state.stats["stress"] = max(0, st.session_state.stats["stress"] - sr)
            st.session_state.stats["exp"] += exp
            en = st.session_state.stats["level"]*30
            if st.session_state.stats["exp"] >= en:
                st.session_state.stats["level"]+=1; st.session_state.stats["exp"]-=en
                st.session_state.stats["max_hp"]+=10; st.session_state.stats["hp"]=st.session_state.stats["max_hp"]
                st.session_state.stats["attack"]+=2; st.session_state.stats["defense"]+=2
                qe += f"🎉 LEVEL UP! Lv.{st.session_state.stats['level']}\n"
            qe += f"⚔️ {q['name']} 클리어! 💥{dmg}dmg 😌-{sr}스트레스 ⭐+{exp}EXP"
            if st.session_state.monster_hp <= 0:
                st.session_state.defeated_monsters += 1
                nm = get_current_monster(st.session_state.stats["stress"])
                st.session_state.monster_hp = nm["hp"]
                qe += f"\n🏆 처치! → {nm['emoji']} {nm['name']} 출현!"
        elif st.session_state.stats["stress"] > 60:
            cm = get_current_monster(st.session_state.stats["stress"])
            db = def_bonus(st.session_state.stats["defense"])
            ad = max(1, cm["attack"]//5 - db)
            st.session_state.stats["hp"] = max(0, st.session_state.stats["hp"]-ad)
            qe = f"💀 {cm['name']} 반격! HP -{ad}"

        st.markdown(result["answer"])
        mi = result["monster"]
        st.info(f"{mi['emoji']} **{mi['name']}**: {result['monster_dialogue']}")
        if qe: st.success(qe)

    st.session_state.messages.append({
        "role":"assistant","content":result["answer"],
        "monster_dialogue":result["monster_dialogue"],
        "monster_info":{"name":mi["name"],"emoji":mi["emoji"]},
        "quest_effect":qe or None,
    })
