import random

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

# ============================================================
# 감정 RPG 챗봇 - 스트레스 몬스터 배틀 시스템
# ============================================================

# 몬스터 정의: 스트레스 지수에 따라 다른 몬스터 등장
MONSTERS = {
    "low": {
        "name": "미미크 슬라임",
        "emoji": "🫠",
        "hp": 30,
        "attack": 5,
        "description": "감정의 찌꺼기로 태어난 약체 몬스터. 처치하면 기분 좋은 아이템을 드랍한다.",
        "tone": "약간 건방지지만 애교 있는 말투, 자기가 약한 걸 아는 허세쟁이",
        "dialogue": [
            "흐흥, 나 아직 안 죽었거든? ...근데 산책 한 번이면 좀 위험하긴 해.",
            "야야야 너 오늘 컨디션 괜찮은 거 알아. 나한테 좀 봐줘라.",
            "...솔직히 나 HP 30이야. 네가 뭐 하나만 하면 나 끝남.",
        ]
    },
    "medium": {
        "name": "망각의 그림자",
        "emoji": "🌑",
        "hp": 60,
        "attack": 12,
        "description": "네가 미뤄둔 감정들이 뭉쳐서 생긴 존재. 무시하면 더 커진다.",
        "tone": "조용하고 날카로운 말투, 정곡을 찌르듯 말하는 스타일",
        "dialogue": [
            "...또 미루고 있지? 난 네가 외면할수록 강해져.",
            "괜찮은 척 하는 거 다 보여. 그래서 내가 여기 있는 거야.",
            "뭐라도 하나 해봐. 안 그러면 내가 네 HP를 갉아먹을 거야.",
        ]
    },
    "high": {
        "name": "카오스 드래곤",
        "emoji": "🐉",
        "hp": 100,
        "attack": 25,
        "description": "스트레스가 임계점을 넘어 현현한 최종 보스. 방치하면 게임오버.",
        "tone": "무겁고 압도적이지만, 가끔 인간적인 면을 보이는 최종보스 말투",
        "dialogue": [
            "크크... 네 한계가 나를 만들었다. 하지만 아직 끝은 아니야.",
            "...이봐 모험가. 지금 쓰러지면 그건 네 탓이 아니야. 근데 일어나야 해.",
            "나를 이기는 방법? 간단해. 지금 당장 뭐라도 하나 해. 진심이야.",
        ]
    }
}

# 퀘스트 정의
QUESTS = {
    "산책": {"damage": 20, "emoji": "🚶", "description": "10분 산책하기", "exp": 15},
    "심호흡": {"damage": 10, "emoji": "🌬️", "description": "깊은 호흡 5회", "exp": 8},
    "스트레칭": {"damage": 15, "emoji": "🧘", "description": "5분 스트레칭", "exp": 12},
    "물마시기": {"damage": 8, "emoji": "💧", "description": "물 한 잔 마시기", "exp": 5},
    "음악감상": {"damage": 12, "emoji": "🎵", "description": "좋아하는 음악 1곡 듣기", "exp": 10},
    "일기쓰기": {"damage": 18, "emoji": "📝", "description": "오늘 감정 3줄 적기", "exp": 14},
}


def get_stress_level(stress: int) -> str:
    """스트레스 수치에 따른 레벨 반환"""
    if stress <= 30:
        return "low"
    elif stress <= 60:
        return "medium"
    else:
        return "high"


def get_current_monster(stress: int) -> dict:
    """현재 스트레스 수준에 맞는 몬스터 반환"""
    level = get_stress_level(stress)
    return MONSTERS[level]


def get_status_bar(current: int, maximum: int, length: int = 10) -> str:
    """상태바 시각화"""
    filled = int((current / maximum) * length)
    bar = "█" * filled + "░" * (length - filled)
    return f"[{bar}] {current}/{maximum}"


def format_player_stats(stats: dict) -> str:
    """플레이어 능력치를 RPG 스타일로 포맷팅"""
    stress = stats.get("stress", 50)
    hp = stats.get("hp", 100)
    max_hp = stats.get("max_hp", 100)
    level = stats.get("level", 1)
    exp = stats.get("exp", 0)
    exp_needed = level * 30

    output = f"""
⚔️ **모험가 상태창** ⚔️
━━━━━━━━━━━━━━━━━━━━
🎭 레벨: {level} | EXP: {get_status_bar(exp, exp_needed)}
❤️ HP: {get_status_bar(hp, max_hp)}
😤 스트레스: {get_status_bar(stress, 100)}
🛡️ 방어력 (회복력): {stats.get('defense', 10)}
⚡ 공격력 (의지력): {stats.get('attack', 10)}
━━━━━━━━━━━━━━━━━━━━"""
    return output


def format_monster_stats(monster: dict, monster_hp: int) -> str:
    """몬스터 상태를 포맷팅"""
    output = f"""
{monster['emoji']} **{monster['name']}** {monster['emoji']}
━━━━━━━━━━━━━━━━━━━━
❤️ HP: {get_status_bar(monster_hp, monster['hp'])}
⚔️ 공격력: {monster['attack']}
📖 {monster['description']}
━━━━━━━━━━━━━━━━━━━━"""
    return output


def format_quest_list() -> str:
    """퀘스트 목록 포맷팅"""
    output = "\n🗡️ **사용 가능한 퀘스트** 🗡️\n━━━━━━━━━━━━━━━━━━━━\n"
    for name, quest in QUESTS.items():
        output += f"{quest['emoji']} **{name}** - {quest['description']} (데미지: {quest['damage']}, EXP: +{quest['exp']})\n"
    output += "━━━━━━━━━━━━━━━━━━━━\n"
    output += "💡 퀘스트 이름을 말하면 수행할 수 있어요!"
    return output


# LLM 프롬프트 - 스트레스 지수에 따라 말투가 변하는 시스템
SYSTEM_PROMPT_TEMPLATE = """너는 감정 던전 RPG 'MindQuest'의 AI 가이드이자 내레이터다.
플레이어의 감정 상태를 게임 세계관으로 풀어서 설명하고, 적절한 퀘스트를 유도한다.

현재 플레이어 상태:
- 스트레스: {stress}/100
- HP: {hp}/{max_hp}  
- 레벨: {level}
- 현재 던전 보스: {monster_name}

말투 규칙:
{tone_instructions}

너의 역할:
1. 게임 내레이터처럼 상황을 묘사해 (판타지 RPG 느낌)
2. 몬스터({monster_name})가 직접 대사를 치는 것처럼 써
3. 퀘스트(산책, 심호흡, 스트레칭, 물마시기, 음악감상, 일기쓰기)를 자연스럽게 추천
4. 의학적 조언은 절대 하지 마
5. 유치하지 않게, 20대가 공감할 수 있는 톤으로 대화해
6. 적당히 드립도 치고, 공감도 하되 오글거리지 않게

몬스터 성격: {monster_tone}
몬스터 이름: {monster_name}

톤 가이드:
- 스트레스 낮을 때: 가벼운 잡담 느낌. 친한 형/누나가 장난치듯. "ㅋㅋ" 같은 표현 OK
- 스트레스 중간일 때: 담담하지만 은근 걱정하는 느낌. 쿨한 선배가 조언하듯
- 스트레스 높을 때: 진지 모드. 근데 무겁지 않게. 같이 힘들어하면서 행동을 유도
"""

PROMPT = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT_TEMPLATE),
    ("human", "{question}")
])


_chain = None


def _build():
    global _chain

    model = init_chat_model("openai:gpt-4.1-mini")
    output_parser = StrOutputParser()

    _chain = PROMPT | model | output_parser


def get_tone_instructions(stress: int) -> str:
    """스트레스 지수에 따른 말투 지시"""
    if stress <= 30:
        return (
            "- 반말 + 편한 친구 느낌으로 대화\n"
            "- 가볍게 장난치고, 칭찬은 쿨하게\n"
            "- 예: 'ㅋㅋ 오늘 꽤 괜찮은데? 몬스터가 쩔쩔매고 있음'\n"
            "- 이모지 적당히, 오글거리지 않게"
        )
    elif stress <= 60:
        return (
            "- 반말이지만 좀 더 차분하게\n"
            "- 은근히 걱정하면서도 쿨한 척\n"
            "- 예: '좀 지쳐 보이는데... 가벼운 거 하나 해볼래? 안 해도 되긴 한데'\n"
            "- 행동을 강요하지 말고 선택지를 줘"
        )
    else:
        return (
            "- 진지하지만 무겁지 않게\n"
            "- 같이 힘들어하면서도 행동을 유도\n"
            "- 예: '야, 솔직히 지금 좀 심각해. 근데 뭐라도 하나 하면 달라질 수 있어'\n"
            "- 비난 절대 금지. 현실적으로 할 수 있는 걸 제시"
        )


def ask(question: str, stats: dict = None) -> dict:
    """감정 RPG 챗봇 응답 생성"""
    if _chain is None:
        _build()

    if stats is None:
        stats = {
            "stress": 50,
            "hp": 100,
            "max_hp": 100,
            "level": 1,
            "exp": 0,
            "defense": 10,
            "attack": 10,
        }

    stress = stats.get("stress", 50)
    monster = get_current_monster(stress)
    monster_hp = stats.get("monster_hp", monster["hp"])

    # 퀘스트 수행 체크
    quest_result = None
    for quest_name, quest_data in QUESTS.items():
        if quest_name in question:
            quest_result = {
                "name": quest_name,
                "data": quest_data,
            }
            break

    # LLM 호출
    answer = _chain.invoke({
        "stress": stress,
        "hp": stats.get("hp", 100),
        "max_hp": stats.get("max_hp", 100),
        "level": stats.get("level", 1),
        "monster_name": monster["name"],
        "monster_tone": monster["tone"],
        "tone_instructions": get_tone_instructions(stress),
        "question": question,
    })

    # 몬스터 대사 추가
    monster_dialogue = random.choice(monster["dialogue"])

    return {
        "answer": answer,
        "monster_dialogue": monster_dialogue,
        "monster": monster,
        "monster_hp": monster_hp,
        "quest_result": quest_result,
    }
